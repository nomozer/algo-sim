# -*- coding: utf-8 -*-
"""Regression and negative-injection tests for Mission Correction no-answer-leakage output policy."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.planner import DynamicConstructionPlanner
from app.simulation.construction.presentation_adapter import (
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    project_student_facing_construction_bundle,
    validate_student_facing_no_answer_leakage,
)


REPO_ROOT = Path(__file__).resolve().parents[3]
MANIFEST_PATH = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/geometry-capability-expansion-cross-session-verified-learning"
    / "manifests/ss1_verified_payload_manifest.json"
)


def _load_manifest_by_id() -> dict[str, dict[str, Any]]:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {str(rec["source_case_id"]): rec for rec in data["records"]}


@pytest.mark.parametrize(
    "probe_id",
    [
        "ENT_PYRAMID",
        "ENT_CYLINDER_NAMED",
        "P4_C2_AXIS_POINT_SECTION",
        "P4_C2_AXIS_RATIO_FRUSTUM",
        "P4_C4_CONE_CIRCUM_EXPLICIT_CENTER",
        "P4_C4_HOSTED_POLY_EXPLICIT_CENTER",
        "ENT_HOSTED_INSCRIBED_SPHERE",
        "GOAL_LENGTH_RATIO",
    ],
)
def test_student_facing_outputs_have_zero_answer_leakage_and_strip_cleanly(probe_id: str) -> None:
    by_id = _load_manifest_by_id()
    rec = by_id[probe_id]
    pt = rec["original_problem_text"]
    br = bridge_verified_facts_to_construction_input(case_id=probe_id, problem_text=pt, raw_facts_payload=rec["verified_typed_facts"])
    assert br.accepted and br.frame is not None
    res = DynamicConstructionPlanner().plan(frame=br.frame, goal_specs=br.goal_specs)
    assert res.plans

    bundle = compile_multiplan_scene3d_bundle(br.frame, res.plans)
    p0 = res.plans[0]
    sc0 = compile_proof_graph_to_scene3d(br.frame, p0.proof_graph, p0.presentation_graph)
    gnodes = [n for n in p0.proof_graph.nodes if n.node_type == "GOAL"]
    ans_tokens = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)

    audit = validate_student_facing_no_answer_leakage(
        p0.proof_graph,
        p0.presentation_graph,
        sc0,
        target_answers=ans_tokens,
        method_label=bundle["plans"][0].get("method_label"),
        given_texts=(pt,),
    )
    assert audit["valid"] and audit["issue_count"] == 0, audit["issues"]

    for step in p0.presentation_graph.steps:
        assert step.learner_text.strip().endswith(".")

    safe_bundle = project_student_facing_construction_bundle(bundle)
    mv = safe_bundle.get("multiplan_validation") or {}
    assert "unique_answer" not in mv
    for pl in safe_bundle.get("plans") or ():
        assert "answer" not in pl
        assert "answers" not in pl
        sc = pl.get("scene3d") or {}
        assert len(sc.get("objects") or ()) > 0
        assert len(sc.get("events") or ()) >= 2
        for obj in sc.get("objects") or ():
            if obj.get("type") == "quantity" and obj.get("origin") != "given":
                assert "value" not in obj
                assert "exact" not in obj


def test_negative_leak_injection_is_caught_on_all_surfaces() -> None:
    by_id = _load_manifest_by_id()
    rec = by_id["P4_C2_AXIS_POINT_SECTION"]
    pt = rec["original_problem_text"]
    br = bridge_verified_facts_to_construction_input(case_id="leak_neg", problem_text=pt, raw_facts_payload=rec["verified_typed_facts"])
    assert br.accepted and br.frame is not None
    res = DynamicConstructionPlanner().plan(frame=br.frame, goal_specs=br.goal_specs)
    p0 = res.plans[0]
    sc0 = compile_proof_graph_to_scene3d(br.frame, p0.proof_graph, p0.presentation_graph)

    # 1. Clean baseline passes
    base = validate_student_facing_no_answer_leakage(p0.proof_graph, p0.presentation_graph, sc0, target_answers=("4π",), given_texts=(pt,))
    assert base["valid"]

    # 2. Inject leak in scene3d event learner_text
    sc_ev = copy.deepcopy(sc0)
    sc_ev["events"][-1]["learner_text"] = "Kết luận giá trị: 4π."
    r_ev = validate_student_facing_no_answer_leakage(p0.proof_graph, p0.presentation_graph, sc_ev, target_answers=("4π",), given_texts=(pt,))
    assert not r_ev["valid"] and len(r_ev["issues"]) >= 1

    # 3. Inject leak in scene3d object role
    sc_role = copy.deepcopy(sc0)
    sc_role["objects"][0]["role"] = "Đáp số là 4π"
    r_role = validate_student_facing_no_answer_leakage(p0.proof_graph, p0.presentation_graph, sc_role, target_answers=("4π",), given_texts=(pt,))
    assert not r_role["valid"]

    # 4. Inject leak in method_label
    r_meth = validate_student_facing_no_answer_leakage(
        p0.proof_graph,
        p0.presentation_graph,
        sc0,
        target_answers=("4π",),
        method_label="Phương pháp tính ra 4π",
        given_texts=(pt,),
    )
    assert not r_meth["valid"]
