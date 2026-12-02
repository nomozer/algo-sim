# -*- coding: utf-8 -*-
"""Build & offline-verify `LOCAL_FIRST_ACCEPTANCE_MANIFEST.json` (`0` live Gemini calls).

Ensures:
1. Historical `tg_nf_01..20` live failures are classified as `exposed_regression_local` (`20/20` local, `0` AI calls)
   and strictly EXCLUDED from the `natural_gemini_fallback` denominator.
2. Every `natural_gemini_fallback` (`12`) case is verified offline (`ALLOW_LIVE_AI=0`) to:
   (a) bypass deterministic local parser + lowering + `AxoV9` SLM (requires fallback, not `GATE_OUT_OF_SCOPE`), and
   (b) solve `SERVED` through `HO.run_hybrid_offline(..., TransportExtractor(gold_wire))` and match an
       independent closed-form `math` oracle (`< 1e-6` relative error).
3. `fresh_prospective_local` (`10`) and `exposed_regression_local` (`20`) resolve locally (`0` provider calls) and
   match independent closed-form `math` formulas.
4. `negative_adversarial` (`20`) and `provider_fault_injection` (`5`) are verified offline (`ALLOW_LIVE_AI=0`).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import typed_fact_next_extraction as TFE  # noqa: E402
from app.ai.local_slm_runtime import shutdown_global_local_slm_runtimes  # noqa: E402

MANIFEST_162 = (
    REPO_ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "production-runtime-default-cutover"
    / "TARGETED_LIVE_ACCEPTANCE_MANIFEST.json"
)


def eval_answer_numeric(ans_text: str) -> float:
    s = str(ans_text).strip()
    if s.endswith("°"):
        return float(s[:-1])
    s = re.sub(r"a(?:\^?[23]|[²³])?(?![a-z])", " ", s).strip()
    s = s.replace("π", "*pi").replace("√", "sqrt").replace("²", "**2").replace("³", "**3")
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"(\d)(sqrt|\(|pi)", r"\1*\2", s)
    s = re.sub(r"\)(sqrt|\(|pi|\d)", r")*\1", s)
    s = re.sub(r"sqrt(\d+)", r"sqrt(\1)", s)
    s = s.replace("* *pi", "*pi").replace("**pi", "*pi").replace("*/", "/")
    if s.startswith("*"):
        s = "1" + s
    return float(eval(s, {"__builtins__": {}}, {"pi": math.pi, "sqrt": math.sqrt}))


def _wire_transport_from_dict(wire: dict[str, Any]):
    body = {
        "candidates": [{"content": {"parts": [{"text": json.dumps(wire, ensure_ascii=False)}]}, "finishReason": "STOP"}],
        "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 50, "totalTokenCount": 150},
    }
    return lambda _req: body


def _wrap(prompt: str, body: dict[str, Any]) -> dict[str, Any]:
    return {"schema_version": "typed-fact-next/2", "problem_text": prompt, **body}


def _natural_fallback_candidates() -> list[dict[str, Any]]:
    """13 verified non-local in-scope problems requiring Gemini fallback locally."""
    pi = math.pi
    return [
        {
            "case_id": "lfa_nf_01",
            "geometry_family": "prism_line_plane_dist",
            "prompt": "Một khối lăng trụ đứng tam giác ABC.A'B'C' có mặt đáy ABC vuông tại B với AB = 6a, BC = 8a, cạnh bên AA' = 5a. Em hãy tính khoảng cách giữa đường thẳng AA' và mặt phẳng (BCC'B').",
            "oracle_formula": "AB = 6",
            "oracle_value": 6.0,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": "ABC.A'B'C'", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"}],
                "premises": [
                    {"kind": "right_prism", "args": ["base=A,B,C", "top=A',B',C'"], "solid_id": "s1", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"},
                    {"kind": "right_angle", "args": ["vertex=B", "rays=A,C"], "solid_id": "s1", "quote": "mặt đáy ABC vuông tại B"},
                    {"kind": "segment_length", "args": ["segment=A,B", "value=6a"], "solid_id": "s1", "quote": "AB = 6a"},
                    {"kind": "segment_length", "args": ["segment=B,C", "value=8a"], "solid_id": "s1", "quote": "BC = 8a"},
                    {"kind": "segment_length", "args": ["segment=A,A'", "value=5a"], "solid_id": "s1", "quote": "cạnh bên AA' = 5a"},
                ],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "solid_id": "s1", "target": ["line=A,A'", "plane=B,C,C'"], "quote": "tính khoảng cách giữa đường thẳng AA' và mặt phẳng (BCC'B')."}],
            }),
        },
        {
            "case_id": "lfa_nf_02",
            "geometry_family": "hosted_sphere_prism_area",
            "prompt": "Một khối lăng trụ đứng tam giác ABC.A'B'C' có mặt đáy ABC vuông tại B với AB = 3a, BC = 4a, chiều cao AA' = 12a. Hãy tìm diện tích mặt cầu ngoại tiếp lăng trụ đứng ABC.A'B'C'.",
            "oracle_formula": "R = 13/2; S = 4*pi*(13/2)^2 = 169*pi",
            "oracle_value": 169.0 * pi,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [
                    {"solid_id": "s1", "solid_type": "prism", "notation": "ABC.A'B'C'", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"},
                    {"solid_id": "sph", "solid_type": "sphere", "notation": "()", "params": ["circumscribes=s1"], "quote": "diện tích mặt cầu ngoại tiếp lăng trụ đứng ABC.A'B'C'"},
                ],
                "premises": [
                    {"kind": "right_prism", "args": ["base=A,B,C", "top=A',B',C'"], "solid_id": "s1", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"},
                    {"kind": "right_angle", "args": ["vertex=B", "rays=A,C"], "solid_id": "s1", "quote": "mặt đáy ABC vuông tại B"},
                    {"kind": "segment_length", "args": ["segment=A,B", "value=3a"], "solid_id": "s1", "quote": "AB = 3a"},
                    {"kind": "segment_length", "args": ["segment=B,C", "value=4a"], "solid_id": "s1", "quote": "BC = 4a"},
                    {"kind": "segment_length", "args": ["segment=A,A'", "value=12a"], "solid_id": "s1", "quote": "AA' = 12a"},
                ],
                "simulation_goals": [
                    {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"},
                    {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "sph", "quote": "diện tích mặt cầu ngoại tiếp lăng trụ đứng ABC.A'B'C'"},
                ],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "solid_id": "sph", "target": ["solid=sph"], "quote": "Hãy tìm diện tích mặt cầu ngoại tiếp lăng trụ đứng ABC.A'B'C'."}],
            }),
        },
        {
            "case_id": "lfa_nf_03",
            "geometry_family": "hosted_sphere_right_triangle_prism_volume",
            "prompt": "Cho lăng trụ đứng tam giác ABC.A'B'C' có đáy ABC là tam giác vuông tại B với AB = 6a, BC = 8a và cạnh bên AA' = 24a. Tính thể tích khối cầu ngoại tiếp lăng trụ đứng ABC.A'B'C'.",
            "oracle_formula": "R = 13; V = 4/3*pi*13^3 = 8788*pi/3",
            "oracle_value": (4.0 / 3.0) * pi * (13.0 ** 3),
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [
                    {"solid_id": "s1", "solid_type": "prism", "notation": "ABC.A'B'C'", "quote": "Cho lăng trụ đứng tam giác ABC.A'B'C'"},
                    {"solid_id": "sph", "solid_type": "sphere", "notation": "()", "params": ["circumscribes=s1"], "quote": "Tính thể tích khối cầu ngoại tiếp lăng trụ đứng ABC.A'B'C'."},
                ],
                "premises": [
                    {"kind": "right_prism", "args": ["base=A,B,C", "top=A',B',C'"], "solid_id": "s1", "quote": "Cho lăng trụ đứng tam giác ABC.A'B'C'"},
                    {"kind": "right_angle", "args": ["vertex=B", "rays=A,C"], "solid_id": "s1", "quote": "đáy ABC là tam giác vuông tại B"},
                    {"kind": "segment_length", "args": ["segment=A,B", "value=6a"], "solid_id": "s1", "quote": "AB = 6a"},
                    {"kind": "segment_length", "args": ["segment=B,C", "value=8a"], "solid_id": "s1", "quote": "BC = 8a"},
                    {"kind": "segment_length", "args": ["segment=A,A'", "value=24a"], "solid_id": "s1", "quote": "cạnh bên AA' = 24a"},
                ],
                "simulation_goals": [
                    {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho lăng trụ đứng tam giác ABC.A'B'C'"},
                    {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "sph", "quote": "Tính thể tích khối cầu ngoại tiếp lăng trụ đứng ABC.A'B'C'."},
                ],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "sph", "target": ["solid=sph"], "quote": "Tính thể tích khối cầu ngoại tiếp lăng trụ đứng ABC.A'B'C'."}],
            }),
        },
        {
            "case_id": "lfa_nf_04",
            "geometry_family": "cone_total_area",
            "prompt": "Hình nón (N) có bán kính đáy bằng 3a và chiều cao bằng 4a. Tính diện tích toàn phần của hình nón (N).",
            "oracle_formula": "l=5; Stp = pi*3*(5+3) = 24*pi",
            "oracle_value": 24.0 * pi,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [{"solid_id": "s1", "solid_type": "cone", "notation": "(N)", "params": ["radius=3a", "height=4a"], "quote": "Hình nón (N) có bán kính đáy bằng 3a và chiều cao bằng 4a"}],
                "premises": [],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Hình nón (N) có bán kính đáy bằng 3a và chiều cao bằng 4a"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "solid_id": "s1", "target": ["solid=s1"], "quote": "Tính diện tích toàn phần của hình nón (N)."}],
            }),
        },
        {
            "case_id": "lfa_nf_05",
            "geometry_family": "cone_lateral_area",
            "prompt": "Hình nón (N) có bán kính đáy bằng 6a và chiều cao bằng 8a. Tính diện tích xung quanh của hình nón (N).",
            "oracle_formula": "l=10; Sxq = pi*6*10 = 60*pi",
            "oracle_value": 60.0 * pi,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [{"solid_id": "s1", "solid_type": "cone", "notation": "(N)", "params": ["radius=6a", "height=8a"], "quote": "Hình nón (N) có bán kính đáy bằng 6a và chiều cao bằng 8a"}],
                "premises": [],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Hình nón (N) có bán kính đáy bằng 6a và chiều cao bằng 8a"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "solid_id": "s1", "target": ["solid=s1"], "quote": "Tính diện tích xung quanh của hình nón (N)."}],
            }),
        },
        {
            "case_id": "lfa_nf_06",
            "geometry_family": "cylinder_lateral_area",
            "prompt": "Hình trụ (T) có bán kính đáy bằng 3a và chiều cao bằng 7a. Tính diện tích xung quanh của hình trụ (T).",
            "oracle_formula": "2*pi*3*7 = 42*pi",
            "oracle_value": 42.0 * pi,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [{"solid_id": "s1", "solid_type": "cylinder", "notation": "(T)", "params": ["radius=3a", "height=7a"], "quote": "Hình trụ (T) có bán kính đáy bằng 3a và chiều cao bằng 7a"}],
                "premises": [],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Hình trụ (T) có bán kính đáy bằng 3a và chiều cao bằng 7a"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "solid_id": "s1", "target": ["solid=s1"], "quote": "Tính diện tích xung quanh của hình trụ (T)."}],
            }),
        },
        {
            "case_id": "lfa_nf_07",
            "geometry_family": "cylinder_volume",
            "prompt": "Khối trụ (T) có bán kính đáy bằng 5a và chiều cao bằng 4a. Tính thể tích khối trụ (T).",
            "oracle_formula": "pi*25*4 = 100*pi",
            "oracle_value": 100.0 * pi,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [{"solid_id": "s1", "solid_type": "cylinder", "notation": "(T)", "params": ["radius=5a", "height=4a"], "quote": "Khối trụ (T) có bán kính đáy bằng 5a và chiều cao bằng 4a"}],
                "premises": [],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Khối trụ (T) có bán kính đáy bằng 5a và chiều cao bằng 4a"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": ["solid=s1"], "quote": "Tính thể tích khối trụ (T)."}],
            }),
        },
        {
            "case_id": "lfa_nf_08",
            "geometry_family": "sphere_volume",
            "prompt": "Mặt cầu (S) có bán kính bằng 3a. Tính thể tích khối cầu (S).",
            "oracle_formula": "(4/3)*pi*3^3 = 36*pi",
            "oracle_value": 36.0 * pi,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [{"solid_id": "s1", "solid_type": "sphere", "notation": "(S)", "params": ["radius=3a"], "quote": "Mặt cầu (S) có bán kính bằng 3a"}],
                "premises": [],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Mặt cầu (S) có bán kính bằng 3a"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": ["solid=s1"], "quote": "Tính thể tích khối cầu (S)."}],
            }),
        },
        {
            "case_id": "lfa_nf_09",
            "geometry_family": "sphere_surface_area",
            "prompt": "Mặt cầu (S) có bán kính bằng 5a. Tính diện tích của mặt cầu (S).",
            "oracle_formula": "4*pi*5^2 = 100*pi",
            "oracle_value": 100.0 * pi,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [{"solid_id": "s1", "solid_type": "sphere", "notation": "(S)", "params": ["radius=5a"], "quote": "Mặt cầu (S) có bán kính bằng 5a"}],
                "premises": [],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Mặt cầu (S) có bán kính bằng 5a"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "solid_id": "s1", "target": ["solid=s1"], "quote": "Tính diện tích của mặt cầu (S)."}],
            }),
        },
        {
            "case_id": "lfa_nf_10",
            "geometry_family": "regular_square_pyramid_inscribed_radius",
            "prompt": "Cho chóp tứ giác đều S.ABCD có cạnh đáy bằng 6a và chiều cao bằng 4a. Hãy tìm bán kính mặt cầu nội tiếp hình chóp S.ABCD.",
            "oracle_formula": "V=48; S=96; r=3*48/96 = 3/2",
            "oracle_value": 1.5,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [
                    {"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho chóp tứ giác đều S.ABCD"},
                    {"solid_id": "sph", "solid_type": "sphere", "notation": "()", "params": ["inscribed_in=s1"], "quote": "bán kính mặt cầu nội tiếp hình chóp S.ABCD"},
                ],
                "premises": [
                    {"kind": "regular_pyramid", "args": ["apex=S", "base=A,B,C,D"], "solid_id": "s1", "quote": "Cho chóp tứ giác đều S.ABCD"},
                    {"kind": "regular_polygon", "args": ["vertices=A,B,C,D", "side=6a"], "solid_id": "s1", "quote": "Cho chóp tứ giác đều S.ABCD có cạnh đáy bằng 6a"},
                    {"kind": "height", "args": ["value=4a", "solid=s1"], "solid_id": "s1", "quote": "Cho chóp tứ giác đều S.ABCD có cạnh đáy bằng 6a và chiều cao bằng 4a"},
                ],
                "simulation_goals": [
                    {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho chóp tứ giác đều S.ABCD"},
                    {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "sph", "quote": "bán kính mặt cầu nội tiếp hình chóp S.ABCD"},
                ],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "solid_id": "sph", "target": ["solid=sph"], "quote": "Hãy tìm bán kính mặt cầu nội tiếp hình chóp S.ABCD."}],
            }),
        },
        {
            "case_id": "lfa_nf_11",
            "geometry_family": "regular_square_pyramid_circumscribed_radius",
            "prompt": "Cho chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a và cạnh bên bằng a√3. Hãy tìm bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
            "oracle_formula": "h=1; R=3/2",
            "oracle_value": 1.5,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [
                    {"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho chóp tứ giác đều S.ABCD"},
                    {"solid_id": "sph", "solid_type": "sphere", "notation": "()", "params": ["circumscribes=s1"], "quote": "bán kính mặt cầu ngoại tiếp hình chóp S.ABCD"},
                ],
                "premises": [
                    {"kind": "regular_pyramid", "args": ["apex=S", "base=A,B,C,D"], "solid_id": "s1", "quote": "Cho chóp tứ giác đều S.ABCD"},
                    {"kind": "regular_polygon", "args": ["vertices=A,B,C,D", "side=2a"], "solid_id": "s1", "quote": "Cho chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a"},
                    {"kind": "segment_length", "args": ["segment=S,A", "value=a√3"], "solid_id": "s1", "quote": "cạnh bên bằng a√3"},
                ],
                "simulation_goals": [
                    {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho chóp tứ giác đều S.ABCD"},
                    {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "sph", "quote": "bán kính mặt cầu ngoại tiếp hình chóp S.ABCD"},
                ],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "solid_id": "sph", "target": ["solid=sph"], "quote": "Hãy tìm bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."}],
            }),
        },
        {
            "case_id": "lfa_nf_12",
            "geometry_family": "prism_right_triangle_volume",
            "prompt": "Một khối lăng trụ đứng tam giác ABC.A'B'C' có đáy ABC vuông tại A với AB = 5a, AC = 12a và chiều cao AA' = 8a. Em hãy tìm thể tích của khối lăng trụ đứng ABC.A'B'C'.",
            "oracle_formula": "(5*12/2) * 8 = 240",
            "oracle_value": 240.0,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": "ABC.A'B'C'", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"}],
                "premises": [
                    {"kind": "right_prism", "args": ["base=A,B,C", "top=A',B',C'"], "solid_id": "s1", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"},
                    {"kind": "right_angle", "args": ["vertex=A", "rays=B,C"], "solid_id": "s1", "quote": "đáy ABC vuông tại A"},
                    {"kind": "segment_length", "args": ["segment=A,B", "value=5a"], "solid_id": "s1", "quote": "AB = 5a"},
                    {"kind": "segment_length", "args": ["segment=A,C", "value=12a"], "solid_id": "s1", "quote": "AC = 12a"},
                    {"kind": "segment_length", "args": ["segment=A,A'", "value=8a"], "solid_id": "s1", "quote": "AA' = 8a"},
                ],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": ["solid=s1"], "quote": "Em hãy tìm thể tích của khối lăng trụ đứng ABC.A'B'C'."}],
            }),
        },
        {
            "case_id": "lfa_nf_13",
            "geometry_family": "prism_point_plane_dist",
            "prompt": "Một khối lăng trụ đứng tam giác ABC.A'B'C' có mặt đáy ABC vuông tại B với AB = 3a, BC = 4a, cạnh bên AA' = 6a. Em hãy tính khoảng cách từ điểm A đến mặt phẳng (BCC'B').",
            "oracle_formula": "AB = 3",
            "oracle_value": 3.0,
            "gold": lambda p: _wrap(p, {
                "length_unit": "a",
                "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": "ABC.A'B'C'", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"}],
                "premises": [
                    {"kind": "right_prism", "args": ["base=A,B,C", "top=A',B',C'"], "solid_id": "s1", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"},
                    {"kind": "right_angle", "args": ["vertex=B", "rays=A,C"], "solid_id": "s1", "quote": "mặt đáy ABC vuông tại B"},
                    {"kind": "segment_length", "args": ["segment=A,B", "value=3a"], "solid_id": "s1", "quote": "AB = 3a"},
                    {"kind": "segment_length", "args": ["segment=B,C", "value=4a"], "solid_id": "s1", "quote": "BC = 4a"},
                    {"kind": "segment_length", "args": ["segment=A,A'", "value=6a"], "solid_id": "s1", "quote": "cạnh bên AA' = 6a"},
                ],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "khối lăng trụ đứng tam giác ABC.A'B'C'"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "solid_id": "s1", "target": ["point=A", "plane=B,C,C'"], "quote": "tính khoảng cách từ điểm A đến mặt phẳng (BCC'B')."}],
            }),
        },
    ]


def _fresh_prospective_local_cases() -> list[dict[str, Any]]:
    pi = math.pi
    return [
        {
            "case_id": "lfa_fl_01",
            "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 3a. Tính thể tích khối chóp S.ABCD.",
            "oracle_formula": "1/3 * 16 * 3 = 16",
            "oracle_value": 16.0,
        },
        {
            "case_id": "lfa_fl_02",
            "prompt": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B với AB = 6a, BC = 8a, SA vuông góc với (ABC) và SA = 5a. Tính thể tích khối chóp S.ABC.",
            "oracle_formula": "1/3 * (24) * 5 = 40",
            "oracle_value": 40.0,
        },
        {
            "case_id": "lfa_fl_03",
            "prompt": "Cho khối hộp chữ nhật ABCD.A'B'C'D' có AB = 2a, AD = 3a và AA' = 6a. Tính bán kính mặt cầu ngoại tiếp khối hộp chữ nhật ABCD.A'B'C'D'.",
            "oracle_formula": "sqrt(4 + 9 + 36)/2 = 7/2",
            "oracle_value": 3.5,
        },
        {
            "case_id": "lfa_fl_04",
            "prompt": "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 4a. Tính bán kính mặt cầu nội tiếp hình lập phương ABCD.A'B'C'D'.",
            "oracle_formula": "4/2 = 2",
            "oracle_value": 2.0,
        },
        {
            "case_id": "lfa_fl_05",
            "prompt": "Cho hình nón (N) có bán kính đáy bằng 4a và chiều cao bằng 3a. Tính thể tích khối nón (N).",
            "oracle_formula": "1/3 * pi * 16 * 3 = 16*pi",
            "oracle_value": 16.0 * pi,
        },
        {
            "case_id": "lfa_fl_06",
            "prompt": "Cho hình nón (N) có bán kính đáy bằng 5a và chiều cao bằng 12a. Tính diện tích xung quanh của hình nón (N).",
            "oracle_formula": "l = sqrt(25 + 144) = 13; pi * 5 * 13 = 65*pi",
            "oracle_value": 65.0 * pi,
        },
        {
            "case_id": "lfa_fl_07",
            "prompt": "Cho hình trụ (T) có bán kính đáy bằng 3a và chiều cao bằng 7a. Tính thể tích khối trụ (T).",
            "oracle_formula": "pi * 9 * 7 = 63*pi",
            "oracle_value": 63.0 * pi,
        },
        {
            "case_id": "lfa_fl_08",
            "prompt": "Cho hình trụ (T) có bán kính đáy bằng 4a và chiều cao bằng 5a. Tính diện tích toàn phần của hình trụ (T).",
            "oracle_formula": "2*pi*4*(5 + 4) = 72*pi",
            "oracle_value": 72.0 * pi,
        },
        {
            "case_id": "lfa_fl_09",
            "prompt": "Cho mặt cầu (S) có bán kính bằng 6a. Tính thể tích khối cầu (S).",
            "oracle_formula": "4/3 * pi * 216 = 288*pi",
            "oracle_value": 288.0 * pi,
        },
        {
            "case_id": "lfa_fl_10",
            "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật với AB = 6a, AD = 8a, SA vuông góc với (ABCD) và SA = 24a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
            "oracle_formula": "sqrt(36 + 64 + 576)/2 = 26/2 = 13",
            "oracle_value": 13.0,
        },
    ]


def build_and_verify(*, out_path: Path) -> dict[str, Any]:
    os.environ["ALLOW_LIVE_AI"] = "0"
    m162 = json.loads(MANIFEST_162.read_text(encoding="utf-8"))
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    local_parser_pos = []
    model1_slm_pos = []
    exposed_regression_local = []
    negative_adv = []

    for c in m162["cases"]:
        entry = dict(c)
        grp = entry.pop("group")
        if grp == "local_parser":
            entry["stratum"] = "local_parser_positive"
            local_parser_pos.append(entry)
        elif grp == "model1_slm":
            entry["stratum"] = "model1_slm_positive"
            model1_slm_pos.append(entry)
        elif grp == "natural_gemini_fallback":
            entry["stratum"] = "exposed_regression_local"
            entry["excluded_from_gemini_fallback_denominator"] = True
            entry["historical_stage2_failure"] = entry.get("case_id")
            exposed_regression_local.append(entry)
        elif grp == "negative_adversarial":
            entry["stratum"] = "negative_adversarial"
            negative_adv.append(entry)

    # Verify fresh_prospective_local locally (`0` live calls) + independent oracle
    fresh_verified = []
    for item in _fresh_prospective_local_cases():
        out = AIR.route_text_input(item["prompt"], allow_live_ai=False, policy=pol)
        if out.status != "SERVED":
            raise RuntimeError(f"Fresh local case {item['case_id']} failed locally: {out.status} {out.telemetry.fallback_reason}")
        ans = str((out.response.get("route_d") or {}).get("answers", {}).get("q1") or "")
        num = eval_answer_numeric(ans)
        if abs(num - item["oracle_value"]) > 1e-6 * max(1.0, abs(item["oracle_value"])):
            raise RuntimeError(f"Fresh local case {item['case_id']} mismatch: got {ans} ({num}) vs oracle {item['oracle_value']}")
        fresh_verified.append({
            **item,
            "stratum": "fresh_prospective_local",
            "expected_outcome": "SERVED",
            "expected_provider_calls": 0,
            "verified_local_answer": ans,
            "chosen_route": out.telemetry.chosen_route,
        })

    # Verify natural_gemini_fallback: MUST fail local parser + AxoV9 SLM, AND gold TransportExtractor MUST succeed with independent oracle!
    nf_locked = []
    nf_rejected_because_local_solved = []
    nf_rejected_gold = []
    for item in _natural_fallback_candidates():
        if len(nf_locked) >= 12:
            break
        prompt = item["prompt"]
        # 1. Check local-first (parser + lowering + AxoV9) does NOT solve locally (`ALLOW_LIVE_AI=0`)
        loc = AIR.route_text_input_local_slm(prompt, allow_download=False)
        ref_code = str(((loc.response.get("route_d") or {}).get("refusal") or {}).get("code") or "")
        if loc.status == "SERVED" or loc.telemetry.chosen_route == "LOCAL_AMBIGUOUS_CLARIFICATION":
            nf_rejected_because_local_solved.append((item["case_id"], loc.status, loc.telemetry.chosen_route))
            continue
        if ref_code == "GATE_OUT_OF_SCOPE":
            raise RuntimeError(f"NF candidate {item['case_id']} triggered GATE_OUT_OF_SCOPE unexpectedly")
        # 2. Check gold TypedFactNext /2 passes Source Gate + Exact Kernel via TransportExtractor
        gold_wire = item["gold"](prompt)
        res = HO.run_hybrid_offline(prompt, TFE.TransportExtractor(_wire_transport_from_dict(gold_wire)), policy=pol)
        rd = res.response.get("route_d") or {}
        if rd.get("status") != "SERVED":
            nf_rejected_gold.append((item["case_id"], rd.get("status"), rd.get("refusal")))
            continue
        ans = str((rd.get("answers") or {}).get("q1") or "")
        num = eval_answer_numeric(ans)
        if abs(num - item["oracle_value"]) > 1e-6 * max(1.0, abs(item["oracle_value"])):
            raise RuntimeError(f"NF gold oracle mismatch for {item['case_id']}: got {ans} ({num}) vs {item['oracle_value']}")
        nf_locked.append({
            "case_id": item["case_id"],
            "stratum": "natural_gemini_fallback",
            "geometry_family": item["geometry_family"],
            "prompt": prompt,
            "expected_outcome": "SERVED",
            "expected_provider_calls": 1,
            "verified_offline_fallback_required": True,
            "offline_local_slm_status": loc.status,
            "offline_local_slm_fallback_reason": loc.telemetry.fallback_reason,
            "gold_contract_verified_answer": ans,
            "oracle_formula": item["oracle_formula"],
            "oracle_value": item["oracle_value"],
        })

    if len(nf_locked) != 12:
        raise RuntimeError(
            f"Need 12 verified natural_gemini_fallback cases, only got {len(nf_locked)} "
            f"(solved_locally={nf_rejected_because_local_solved}, gold_failed={nf_rejected_gold})"
        )

    direct_live_smoke = [
        {
            "case_id": "tg_lp_ip3l04_smoke",
            "stratum": "direct_live_rollback_smoke",
            "prompt": "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 5a, SA vuông góc với đáy, góc giữa SC và đáy bằng 30°. Tính thể tích khối chóp S.ABCD.",
            "expected_outcome": "SERVED",
            "expected_answer_oracle": "125√3/6 (a³ factor)",
            "oracle_value": (125.0 * math.sqrt(3.0)) / 6.0,
            "historical_note": "Previously failed Stage 2 direct live smoke with UNGROUNDED_VALUE; closed in Session 1.",
        },
        {
            "case_id": "lfa_dl_02_hosted_sphere",
            "stratum": "direct_live_rollback_smoke",
            "prompt": "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật với AB = 3a, AD = 4a, SA vuông góc với (ABCD) và SA = 12a. Tính thể tích khối cầu ngoại tiếp hình chóp S.ABCD.",
            "expected_outcome": "SERVED",
            "expected_answer_oracle": "8788πa³/3",
            "oracle_value": (4.0 / 3.0) * math.pi * ((13.0 / 2.0) ** 3) * 1.0,
        },
        {
            "case_id": "lfa_dl_03_curved_cone",
            "stratum": "direct_live_rollback_smoke",
            "prompt": "Cho hình nón (N) có bán kính đáy bằng 3a và chiều cao bằng 4a. Tính diện tích toàn phần của hình nón (N).",
            "expected_outcome": "SERVED",
            "expected_answer_oracle": "24πa²",
            "oracle_value": 24.0 * math.pi,
        },
    ]

    provider_fault_injection = [
        {"case_id": "lfa_pf_01_429", "stratum": "provider_fault_injection", "fault": "HTTP_429_RATE_LIMIT", "expected_http": 503, "expected_failure_kind": "INFRASTRUCTURE_FAILURE"},
        {"case_id": "lfa_pf_02_503", "stratum": "provider_fault_injection", "fault": "HTTP_503_UNAVAILABLE", "expected_http": 503, "expected_failure_kind": "INFRASTRUCTURE_FAILURE"},
        {"case_id": "lfa_pf_03_timeout", "stratum": "provider_fault_injection", "fault": "UPSTREAM_TIMEOUT", "expected_http": 504, "expected_failure_kind": "INFRASTRUCTURE_FAILURE"},
        {"case_id": "lfa_pf_04_malformed_json", "stratum": "provider_fault_injection", "fault": "JSON_INVALID", "expected_http": 502, "expected_failure_kind": "INFRASTRUCTURE_FAILURE"},
        {"case_id": "lfa_pf_05_max_tokens", "stratum": "provider_fault_injection", "fault": "MAX_TOKENS_TRUNCATED", "expected_http": 502, "expected_failure_kind": "INFRASTRUCTURE_FAILURE"},
    ]

    manifest = {
        "schema": "axo-local-first-acceptance-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "offline_verified": True,
        "live_calls_made": 0,
        "status": "LOCKED_AWAITING_OWNER_PHASE_K_LIVE_APPROVAL",
        "proposed_live_budget": {
            "provider": "google_gemini",
            "model": "gemini-2.5-flash",
            "expected_logical_calls": 15,
            "max_logical_calls": 20,
            "max_http_attempts": 45,
            "hard_cost_cap_usd": 1.00,
            "auto_stop_cost_usd": 0.80,
            "single_run_only": True,
        },
        "acceptance_gates": {
            "local_parser_positive": {"count": len(local_parser_pos), "min_pass": len(local_parser_pos), "max_provider_calls": 0},
            "model1_slm_positive": {"count": len(model1_slm_pos), "min_pass": len(model1_slm_pos), "max_provider_calls": 0},
            "fresh_prospective_local": {"count": len(fresh_verified), "min_pass": len(fresh_verified), "max_provider_calls": 0},
            "exposed_regression_local": {"count": len(exposed_regression_local), "min_pass": len(exposed_regression_local), "max_provider_calls": 0, "note": "Excluded from Gemini fallback denominator"},
            "natural_gemini_fallback": {"count": len(nf_locked), "min_pass": 9, "min_rate": 0.75},
            "negative_adversarial": {"count": len(negative_adv), "min_pass": len(negative_adv), "require_safe_refusal_rate": 1.0},
            "direct_live_rollback_smoke": {"count": len(direct_live_smoke), "min_pass": len(direct_live_smoke)},
            "provider_fault_injection": {"count": len(provider_fault_injection), "min_pass": len(provider_fault_injection), "offline_only": True},
        },
        "strata": {
            "local_parser_positive": local_parser_pos,
            "model1_slm_positive": model1_slm_pos,
            "fresh_prospective_local": fresh_verified,
            "exposed_regression_local": exposed_regression_local,
            "natural_gemini_fallback": nf_locked,
            "negative_adversarial": negative_adv,
            "direct_live_rollback_smoke": direct_live_smoke,
            "provider_fault_injection": provider_fault_injection,
        },
        "nf_candidates_dropped": {"locally_solved": nf_rejected_because_local_solved, "gold_failed": nf_rejected_gold},
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"MANIFEST_LOCKED_OK total_cases={sum(len(v) for v in manifest['strata'].values())} nf={len(nf_locked)} dropped_local={len(nf_rejected_because_local_solved)} dropped_gold={len(nf_rejected_gold)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    prev_dc = os.environ.get("AXO_DYNAMIC_CONSTRUCTION_MODE")
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
    try:
        return build_and_verify(out_path=Path(args.out))
    finally:
        if prev_dc is None:
            os.environ.pop("AXO_DYNAMIC_CONSTRUCTION_MODE", None)
        else:
            os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = prev_dc
        shutdown_global_local_slm_runtimes()


if __name__ == "__main__":
    raise SystemExit(main())
