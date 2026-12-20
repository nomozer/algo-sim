"""A base angle the SOURCE states (`góc BAD bằng 60°`) is drawn as an arc — and only such an angle.

One authority (`educational_presentation.verified_source_base_angles`) feeds both the narration clause and the
Scene3D field `base_given_angles`; an angle the engine chose to place the base is never presented as a premise.
"""
from __future__ import annotations

import asyncio
import json
from fractions import Fraction as F

from app import main as M
from app.ai.response_projection import project_api_response_for_role
from app.simulation.construction.educational_presentation import verified_source_base_angles
from app.simulation.geometry import exact as E, metric as MT

# Rhombus ABCD with side 2 and ∠BAD = 60° in an affine chart: A=0, B=e1, D=e2, Gram = [[4,2],[2,4]].
_VIDS = ["A", "B", "C", "D"]
_PTS = [E.Vec3(F(0), F(0), F(0)), E.Vec3(F(1), F(0), F(0)), E.Vec3(F(1), F(1), F(0)), E.Vec3(F(0), F(1), F(0))]
_G = MT.Metric(((F(4), F(2), F(0)), (F(2), F(4), F(0)), (F(0), F(0), F(1))))


def test_stated_angle_is_found_and_gram_verified() -> None:
    assert verified_source_base_angles(_VIDS, _PTS, _G, "đáy ABCD là hình thoi, góc BAD bằng 60°") == [(0, "BAD", 60)]
    assert verified_source_base_angles(_VIDS, _PTS, _G, "đáy ABCD là hình thoi, ∠ABC = 120°") == [(1, "ABC", 120)]


def test_unstated_or_contradicted_angle_is_never_a_premise() -> None:
    # Not stated: the 60° the chart carries stays internal.
    assert verified_source_base_angles(_VIDS, _PTS, _G, "đáy ABCD là hình thoi cạnh 2") == []
    # Stated but false on the base (Gram says 60°): no arc, no clause.
    assert verified_source_base_angles(_VIDS, _PTS, _G, "góc BAD bằng 120°") == []
    # Not an interior corner of the base polygon (B, D are not both neighbours of C).
    assert verified_source_base_angles(_VIDS, _PTS, _G, "góc BCA bằng 30°") == []


def _shown_scene(text: str) -> dict:
    raw = asyncio.run(M._analyze_hybrid_route(text, "local-only-scoped", None, None))
    body = project_api_response_for_role(json.loads(raw.body), audience="student")
    env = body.get("envelope") or body
    plans = env.get("alternative_plans") or []
    return (plans[0].get("scene3d") if plans else None) or env.get("scene3d") or {}


def test_route_emits_arc_for_stated_rhombus_angle_on_the_shown_scene() -> None:
    sc = _shown_scene(
        "Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh 2, góc BAD bằng 60°, SA vuông góc với mặt phẳng (ABCD) "
        "và SA = 2. Tính khoảng cách từ A đến mặt phẳng (SBD)."
    )
    marks = sc.get("base_given_angles") or []
    assert [(m["vertex_id"], {m["arm1_id"], m["arm2_id"]}, m["degrees"]) for m in marks] == [("A", {"B", "D"}, 60)]
    base_step = next(
        st["step_index"] for st in sc["formation"]["steps"] if "CONSTRUCT_BASE" in (st.get("formation_roles") or ())
    )
    assert marks[0]["step_index"] == base_step


def test_route_emits_no_given_arc_on_a_square_base() -> None:
    sc = _shown_scene(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với mặt phẳng (ABCD) và SA = 2. "
        "Tính khoảng cách từ A đến mặt phẳng (SBD)."
    )
    assert sc.get("objects"), "square-base problem must be served"
    assert not sc.get("base_given_angles")
