# -*- coding: utf-8 -*-
"""Cycle 1 Regression & Adversarial Tests: Educational Construction Quality & Student-Facing Output Policy (CICESQ)."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.graph import (
    classify_auxiliary_objects,
    compute_suppressed_redundant_presentation_ids,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction import policy as P
from app.simulation.construction.presentation_adapter import (
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    project_student_facing_construction_bundle,
    validate_multiplan_switching,
    validate_projected_student_bundle,
    validate_student_facing_no_answer_leakage,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene

REPO_ROOT = Path(__file__).resolve().parents[3]
SS1_MANIFEST_PATH = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/geometry-capability-expansion-cross-session-verified-learning"
    / "manifests/ss1_verified_payload_manifest.json"
)


def _load_manifest_by_id() -> dict[str, dict[str, Any]]:
    data = json.loads(SS1_MANIFEST_PATH.read_text(encoding="utf-8"))
    return {str(rec["source_case_id"]): rec for rec in data["records"]}


def test_auxiliary_8_class_audit_and_safe_presentation_suppression() -> None:
    """Equivalent collinear `line3` duplicates are safely suppressed from presentation/Scene3D
    while visible perpendicular drop `segment3`, foot `point3`, and exact `ProofGraph` remain 100% intact.
    """
    by_id = _load_manifest_by_id()
    found_suppressed = False
    for pid in ("GOAL_DIST_LINE_PLANE", "GOAL_MULTI_3"):
        rec = by_id[pid]
        pt = rec["original_problem_text"]
        br = bridge_verified_facts_to_construction_input(
            case_id=f"cicesq_aux_suppress_{pid}",
            problem_text=pt,
            raw_facts_payload=rec["verified_typed_facts"],
        )
        assert br.accepted and br.frame is not None
        res = DynamicConstructionPlanner(mode="v2").plan(
            frame=br.frame,
            goal_specs=br.goal_specs,
            budget=SearchBudget(max_plans=3, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"]),
        )
        assert res.plans

        for pl in res.plans:
            cls_map = classify_auxiliary_objects(pl.proof_graph)
            sup = compute_suppressed_redundant_presentation_ids(pl.proof_graph)
            if sup:
                found_suppressed = True
                for oid in sup:
                    # 1. Exact ProofGraph retains full unpruned mathematical object & strict replay passes
                    assert oid in pl.proof_graph.objects
                    assert pl.proof_graph.objects[oid].object_kind == "line3"
                    assert cls_map[oid]["classification"] == "5_EQUIVALENT_DUPLICATE"
                    # 2. Sibling finite segment3 remains materialized in presentation and Scene3D
                    sib_segs = cls_map[oid]["sibling_segments"]
                    assert sib_segs
                    sc = compile_proof_graph_to_scene3d(br.frame, pl.proof_graph, pl.presentation_graph)
                    sc_ids = {o["id"] for o in sc["objects"]}
                    assert oid not in sc_ids
                    for seg_id in sib_segs:
                        assert seg_id in sc_ids
                    # 3. Zero dangling references in events, formation steps, or depends
                    for o in sc["objects"]:
                        assert oid not in (o.get("depends") or ())
                    for ev in sc["events"]:
                        assert oid != ev.get("object")
                        assert oid not in (ev.get("objects") or ())
                    for fst in sc["formation"]["steps"]:
                        assert oid not in (fst.get("visible_ids") or ())
                        assert oid not in (fst.get("focus_ids") or ())
                        assert oid not in (fst.get("highlighted_ids") or ())
                    # 4. Exact L0-L4 Scene3D continuity + witness replay strictly passes
                    rep = verify_full_proof_and_scene(pl.proof_graph, br.frame.chart_metric, scene3d=sc, strict_node_replay=True)
                    assert rep.passed, rep.failure_detail
    assert found_suppressed


def test_dependency_layers_and_presentation_ordering_preserved() -> None:
    """Presentation graph preserves 4 explicit dependency layers, causal step order, and zero internal leaks."""
    by_id = _load_manifest_by_id()
    for probe_id in ("ENT_PYRAMID", "P4_C2_AXIS_RATIO_FRUSTUM", "P4_C4_CONE_CIRCUM_EXPLICIT_CENTER"):
        rec = by_id[probe_id]
        br = bridge_verified_facts_to_construction_input(
            case_id=probe_id,
            problem_text=rec["original_problem_text"],
            raw_facts_payload=rec["verified_typed_facts"],
        )
        assert br.accepted and br.frame is not None
        res = DynamicConstructionPlanner(mode="v2").plan(
            frame=br.frame,
            goal_specs=br.goal_specs,
            budget=SearchBudget(max_plans=3, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"]),
        )
        assert res.plans
        sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
        layers = (sc.get("diagnostics") or {}).get("dependency_layers") or {}
        assert "mathematical_proof_graph" in layers
        assert "construction_dependency_graph" in layers
        assert "presentation_dependency_graph" in layers
        assert "render_dependency_graph" in layers

        seen_steps: set[str] = set()
        for idx, st in enumerate(res.plans[0].presentation_graph.steps):
            assert st.step_index == idx
            for req in st.prerequisite_steps:
                assert req in seen_steps
            assert "op." not in st.learner_text and "VERIFIED" not in st.learner_text
            seen_steps.add(st.step_id)


def test_multiplan_parity_verified_is_computed_never_hardcoded() -> None:
    """`validate_multiplan_switching` derives `answer_parity_verified` from actual plan verification."""
    by_id = _load_manifest_by_id()
    rec = by_id["GOAL_ANGLE_TRIG_COS"]
    br = bridge_verified_facts_to_construction_input(
        case_id="parity_check",
        problem_text=rec["original_problem_text"],
        raw_facts_payload=rec["verified_typed_facts"],
    )
    assert br.accepted and br.frame is not None
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=3, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"]),
    )
    assert len(res.plans) >= 2
    mv_ok = validate_multiplan_switching(br.frame, res.plans)
    assert mv_ok["valid"] is True
    assert mv_ok["answer_parity_verified"] is True

    # Tamper plan 2 answer and verify parity becomes False (never hardcoded True)
    bad_plan = copy.deepcopy(res.plans[1])
    object.__setattr__(bad_plan, "answer", "999999")
    mv_bad = validate_multiplan_switching(br.frame, (res.plans[0], bad_plan))
    assert mv_bad["valid"] is False
    assert mv_bad["answer_parity_verified"] is False


def test_adversarial_target_aware_leakage_and_student_projection() -> None:
    """Adversarial output-policy audit:
    - Single-digit integer (`V = 6`, `đáp số: 6`) caught WITHOUT false-positiving on `'60°'` or given premise.
    - Equivalent fraction/decimal (`1/2` <-> `0.5`), radical (`2/√3` <-> `2√3/3`), and pi (`4π` <-> `4*pi`) caught.
    - Given-value == answer collision preserves given quantity text while blocking computed result disclosure.
    - `project_student_facing_construction_bundle` strips nested keys and `step_summary.result`.
    """
    by_id = _load_manifest_by_id()
    rec = by_id["ENT_PYRAMID"]
    pt = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, BA = BC = 6, SA = 6 và SA vuông góc (ABC). Tính thể tích V."
    br = bridge_verified_facts_to_construction_input(
        case_id="adv_leak",
        problem_text=rec["original_problem_text"],
        raw_facts_payload=rec["verified_typed_facts"],
    )
    assert br.accepted and br.frame is not None
    res = DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs)
    assert res.plans
    p0 = res.plans[0]
    bundle = compile_multiplan_scene3d_bundle(br.frame, res.plans)
    projected = project_student_facing_construction_bundle(bundle)
    assert projected["student_projection_version"] == "student-construction-bundle/1"
    assert projected["audience"] == "student"

    gnodes = [n for n in p0.proof_graph.nodes if n.node_type == "GOAL"]
    ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
    v_proj = validate_projected_student_bundle(projected, target_answers=ans_toks, given_texts=(rec["original_problem_text"],))
    assert v_proj["valid"] is True, v_proj

    # 1. Single-digit integer & premise collision:
    sc_base = copy.deepcopy(projected["plans"][0]["scene3d"])
    # Given premise value ('60°', 'cạnh bằng 6') must NOT false-positive when target answer is '6'
    sc_ok = copy.deepcopy(sc_base)
    sc_ok["objects"][0]["role"] = "Đỉnh ban đầu góc 60° (cạnh 16)"
    r_ok = validate_student_facing_no_answer_leakage(
        p0.proof_graph, p0.presentation_graph, sc_ok, target_answers=("6",), given_texts=(pt,)
    )
    assert r_ok["valid"] is True, r_ok

    # Explicit answer disclosure 'V = 6' or 'bằng 6' MUST be caught!
    sc_digit = copy.deepcopy(sc_base)
    sc_digit["events"][-1]["learner_text"] = "Từ đó tính được V = 6."
    r_digit = validate_student_facing_no_answer_leakage(
        p0.proof_graph, p0.presentation_graph, sc_digit, target_answers=("6",), given_texts=(pt,)
    )
    assert r_digit["valid"] is False

    # 2. Equivalent decimal for fraction ('1/2' -> '0.5') MUST be caught!
    sc_frac = copy.deepcopy(sc_base)
    sc_frac["events"][-1]["explanation"] = "Giá trị góc cosin là 0.5 trên hình."
    r_frac = validate_student_facing_no_answer_leakage(
        p0.proof_graph, p0.presentation_graph, sc_frac, target_answers=("1/2",)
    )
    assert r_frac["valid"] is False

    # 3. Equivalent rationalized radical ('2/√3' -> '2√3/3') and pi ('4π' -> '4*pi') MUST be caught!
    sc_rad = copy.deepcopy(sc_base)
    sc_rad["events"][-1]["learner_text"] = "Khoảng cách là 2√3/3 đơn vị."
    assert not validate_student_facing_no_answer_leakage(
        p0.proof_graph, p0.presentation_graph, sc_rad, target_answers=("2/√3",)
    )["valid"]

    sc_pi = copy.deepcopy(sc_base)
    sc_pi["events"][-1]["learner_text"] = "Diện tích xung quanh 4*pi."
    assert not validate_student_facing_no_answer_leakage(
        p0.proof_graph, p0.presentation_graph, sc_pi, target_answers=("4π",)
    )["valid"]

    # 4. Nested prohibited key or step_summary.result injection MUST fail validate_projected_student_bundle!
    bad_proj = copy.deepcopy(projected)
    bad_proj["plans"][0]["scene3d"]["diagnostics"]["nested_leak"] = {"exact_answer": "4π"}
    v_bad_key = validate_projected_student_bundle(bad_proj, target_answers=("4π",))
    assert not v_bad_key["valid"] and v_bad_key["prohibited_keys_found"]

    bad_parity = copy.deepcopy(projected)
    bad_parity["multiplan_validation"]["answer_parity_verified"] = False
    v_bad_par = validate_projected_student_bundle(bad_parity)
    assert not v_bad_par["valid"] and "answer_parity_verified is not True" in v_bad_par["structural_issues"]

    bad_summary = copy.deepcopy(projected)
    bad_summary["plans"][0]["scene3d"]["formation"]["steps"][-1]["step_summary"]["result"] = "Kết quả = 4π"
    v_bad_sum = validate_projected_student_bundle(bad_summary, target_answers=("4π",))
    assert not v_bad_sum["valid"] and v_bad_sum["leakage_violations"]
