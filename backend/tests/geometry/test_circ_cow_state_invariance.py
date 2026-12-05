# -*- coding: utf-8 -*-
"""Unit tests for copy-on-write MappingProxyType invariants in DynamicConstructionPlanner."""
from __future__ import annotations

from types import MappingProxyType

import pytest

from app.simulation.construction.planner import DynamicConstructionPlanner, _apply_candidate_step
from app.simulation.construction.state import build_initial_frame, make_initial_search_state


def _tetra_frame():
    return build_initial_frame(
        case_id="circ_cow_test",
        problem_text="Cho hinh chop deu S.ABC co AB = a, SA = 2a.",
        solid_spec={
            "solid_name": "S.ABC",
            "solid_type": "pyramid",
            "regular": True,
            "quote": "Cho hinh chop deu S.ABC",
        },
        chart_premises=[
            {
                "id": "p1",
                "kind": "length",
                "role": "premise",
                "points": ["A", "B"],
                "measure": "segment",
                "value": "a",
                "quotes": ["AB = a"],
            },
            {
                "id": "p2",
                "kind": "length",
                "role": "premise",
                "points": ["S", "A"],
                "measure": "segment",
                "value": "2*a",
                "quotes": ["SA = 2a"],
            },
        ],
    )


def test_apply_candidate_step_preserves_mapping_proxy_and_tuple_invariants():
    frame = _tetra_frame()
    assert frame.error_code is None
    s0 = make_initial_search_state(frame)
    s1 = _apply_candidate_step(
        s0,
        frame,
        operator_id="op.midpoint_segment",
        input_id_map={"a": "B", "b": "C"},
        output_label_overrides={"point": "M"},
        params=None,
        pending_resolved_id=None,
        origin="AUXILIARY_CONSTRUCTION",
        learner_hint="Goi M la trung diem BC.",
        step_seq=1,
    )
    assert s1 is not None
    for field_name in ("objects", "key_to_ids", "last_node_by_object", "relation_node_ids", "label_aliases"):
        mapping = getattr(s1, field_name)
        assert isinstance(mapping, MappingProxyType), f"{field_name} must remain MappingProxyType"
    assert all(isinstance(v, tuple) for v in s1.key_to_ids.values())
    assert "M" in s1.objects and "M" not in s0.objects
    # Unchanged mappings reuse parent MappingProxyType directly (zero copy).
    assert s1.label_aliases is s0.label_aliases

    with pytest.raises(TypeError):
        s1.objects["X"] = s1.objects["M"]  # type: ignore[index]

    # Reapplying the exact same midpoint with no pending req or new relation is a no-op returning None,
    # and with a pending req it creates only an alias while sharing s1.objects and relations.
    s_noop = _apply_candidate_step(
        s1,
        frame,
        operator_id="op.midpoint_segment",
        input_id_map={"a": "B", "b": "C"},
        output_label_overrides={"point": "N_dup"},
        params=None,
        pending_resolved_id=None,
        origin="AUXILIARY_CONSTRUCTION",
        learner_hint="dup",
        step_seq=2,
    )
    assert s_noop is None

    s2 = _apply_candidate_step(
        s1,
        frame,
        operator_id="op.midpoint_segment",
        input_id_map={"a": "B", "b": "C"},
        output_label_overrides={"point": "N_alias"},
        params=None,
        pending_resolved_id="req_alias",
        origin="AUXILIARY_CONSTRUCTION",
        learner_hint="alias",
        step_seq=3,
    )
    assert s2 is not None
    assert s2.objects is s1.objects
    assert s2.key_to_ids is s1.key_to_ids
    assert s2.last_node_by_object is s1.last_node_by_object
    assert s2.relations is s1.relations
    assert s2.relation_node_ids is s1.relation_node_ids
    assert s2.resolve_alias("N_alias") == "M"


def test_apply_candidate_step_op_cache_preserves_state_isolation():
    frame = _tetra_frame()
    assert frame.error_code is None
    s0 = make_initial_search_state(frame)
    cache: dict = {}
    s1 = _apply_candidate_step(
        s0,
        frame,
        operator_id="op.midpoint_segment",
        input_id_map={"a": "A", "b": "B"},
        output_label_overrides={"point": "K1"},
        params=None,
        pending_resolved_id=None,
        origin="AUXILIARY_CONSTRUCTION",
        learner_hint="K1",
        step_seq=1,
        op_cache=cache,
    )
    s2 = _apply_candidate_step(
        s0,
        frame,
        operator_id="op.midpoint_segment",
        input_id_map={"a": "A", "b": "B"},
        output_label_overrides={"point": "K2"},
        params=None,
        pending_resolved_id=None,
        origin="AUXILIARY_CONSTRUCTION",
        learner_hint="K2",
        step_seq=2,
        op_cache=cache,
    )
    assert s1 is not None and s2 is not None
    assert cache.get("__hits__") == 1
    assert "K1" in s1.objects and "K1" not in s2.objects
    assert "K2" in s2.objects and "K2" not in s1.objects


def test_planner_plan_succeeds_across_engines_with_cow_states():
    from app.simulation.construction.planner import SearchBudget
    from app.simulation.construction.state import GoalSpec

    frame = _tetra_frame()
    assert frame.error_code is None
    goal = GoalSpec(
        goal_kind="distance_point_plane",
        operands={"point": "A", "plane": ["S", "B", "C"]},
        length_unit="a",
    )
    planner = DynamicConstructionPlanner()
    budgets = (
        SearchBudget(max_plans=2, resource_guard="none"),
        SearchBudget(
            max_plans=2,
            resource_guard="none",
            reuse_operator_results=True,
            enable_prerequisite_intelligence=True,
            enable_certified_early_rejection=True,
            stage_b_max_expansions=120,
            stage_b_progress_window=40,
        ),
    )
    for b in budgets:
        res = planner.plan(frame=frame, goal_spec=goal, budget=b)
        assert res.status == "GOAL_VERIFIED"
        assert len(res.plans) >= 1
