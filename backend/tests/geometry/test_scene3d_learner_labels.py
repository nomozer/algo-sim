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
