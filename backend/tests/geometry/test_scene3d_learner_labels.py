# -*- coding: utf-8 -*-
"""Learner-visible Scene3D text never shows machine object ids (`dt_target_2`, `P2_perp`, `aux_ln_1`, …).

Found in the Chromium E2E screenshot of run `optimized-engine-production-hardening`: step titles read
"Dựng đường thẳng dt_target_2" / "Xác định P2_perp". Machine ids stay in `id`/`reference`/edges; only the
display fields and learner text change (ARCHITECTURE_MAP: entity id ≠ display label).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle, compile_proof_graph_to_scene3d

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_construction_policy import GOALS, _frame  # noqa: E402

MACHINE_ID = re.compile(r"\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b")
DISPLAY_FIELDS = ("label", "display_label", "notation", "role")


def _texts(scene):
    for o in scene["objects"]:
        for f in DISPLAY_FIELDS:
            if isinstance(o.get(f), str):
                yield f"object {o['id']}.{f}", o[f]
    for e in scene["events"]:
        yield f"event {e['step_index']}", e.get("learner_text") or ""
        yield f"event {e['step_index']} explanation", e.get("explanation") or ""
    for s in scene["formation"]["steps"]:
        yield f"step {s['step_id']}", s.get("learner_text") or ""


def _prism_dihedral():
    """accept3_F2_square_prism_006 (agent-generated): its plan builds a dihedral linear angle (one ray per plane)."""
    from app.simulation.construction.operators import GoalSpec
    from app.simulation.construction.state import build_initial_frame

    fr = build_initial_frame(
        case_id="prism_dihedral", problem_text="Cho lăng trụ đứng FPUB.F'P'U'B', đáy FPUB là hình vuông, FP = 2a, FF' = 5a.",
        solid_spec={"base_vertices": ["F", "P", "U", "B"], "quote": "Cho lăng trụ đứng FPUB.F'P'U'B'", "right": True, "solid_name": "FPUB.F'P'U'B'", "solid_type": "prism", "top_vertices": ["F'", "P'", "U'", "B'"]},
        chart_premises=[
            {"id": "p_shape", "kind": "polygon_shape", "points": ["F", "P", "U", "B"], "quotes": ["đáy FPUB là hình vuông"], "role": "premise", "shape": "square"},
            {"id": "p_e1", "kind": "length", "measure": "segment", "points": ["F", "P"], "quotes": ["FP = 2a"], "role": "premise", "value": "2a"},
            {"id": "p_h", "kind": "length", "measure": "segment", "points": ["F", "F'"], "quotes": ["FF' = 5a"], "role": "premise", "value": "5a"},
        ],
        pending_constructions=[], length_unit="a",
    )
    return fr, GoalSpec("angle_plane_plane", {"plane1": ["F", "B'", "U'"], "plane2": ["B", "B'", "F"]}, "a")


@pytest.mark.parametrize("case", [*[(None, g) for g in GOALS], ("prism", None)], ids=[*[g.goal_kind for g in GOALS], "prism_dihedral_linear_angle"])
def test_a_line_depends_only_on_planes_that_contain_it(case):
    """The Scene3D policy (`isIntersectionLineOrSegment`) reads "derived line with ≥ 2 plane3 in `depends`" as a plane–plane
    intersection and refuses the WHOLE scene if it is not in both. A dihedral linear-angle ray lies in ONE plane: run
    final-runtime-closure, Tier C browser, accept3_F2_square_prism_006 showed "Mâu thuẫn phương trình giao tuyến"."""
    from fractions import Fraction

    fr, goal = _prism_dihedral() if case[0] == "prism" else (_frame(), case[1])
    res = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=(goal,), budget=SearchBudget(max_plans=6, max_wall_clock_ms=1e9))
    assert res.plans
    F = lambda v: [Fraction(x) for x in v]  # noqa: E731
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))  # noqa: E731
    for p in res.plans:
        scene = compile_proof_graph_to_scene3d(fr, p.proof_graph, p.presentation_graph)
        objs = {o["id"]: o for o in scene["objects"]}
        for o in objs.values():
            if o["type"] not in ("line3", "segment3") or o["origin"] != "derived" or not o.get("point") or not o.get("direction"):
                continue
            planes = [objs[d] for d in o.get("depends") or () if d in objs and objs[d]["type"] in ("plane3", "polygon3")]
            if len(planes) < 2:
                continue  # one plane dependency (e.g. AH ⟂ (SBC)) is not read as an intersection
            for pl in planes:
                d = pl["id"]
                if pl["type"] == "plane3":
                    n, lp, ld = F(pl["normal"]), F(o["point"]), F(o["direction"])
                    assert dot(ld, n) == 0 and dot([a - b for a, b in zip(lp, F(pl["point"]))], n) == 0, (o["id"], d)


@pytest.mark.parametrize("goal", GOALS, ids=[g.goal_kind for g in GOALS])
def test_scene3d_display_text_has_no_machine_ids(goal):
    fr = _frame()
    res = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=(goal,), budget=SearchBudget(max_plans=6, max_wall_clock_ms=1e9))
    assert res.plans
    for p in res.plans:
        scene = compile_proof_graph_to_scene3d(fr, p.proof_graph, p.presentation_graph)
        pres = [(f"presentation {s.step_id}", s.learner_text) for s in p.presentation_graph.steps]
        leaks = [(where, t) for where, t in (*_texts(scene), *pres) if MACHINE_ID.search(t)]
        assert not leaks, leaks[:5]
        ids = {o["id"] for o in scene["objects"]}
        assert {o["reference"] for o in scene["objects"]} == ids  # machine identity untouched
        labels = [o["display_label"] for o in scene["objects"] if o["origin"] == "derived" and o["type"] in ("point3", "line3", "plane3")]
        assert len(labels) == len(set(labels)), labels  # two derived objects never share a display name
    bundle = compile_multiplan_scene3d_bundle(fr, res.plans)
    assert bundle["multiplan_validation"]["valid"]
