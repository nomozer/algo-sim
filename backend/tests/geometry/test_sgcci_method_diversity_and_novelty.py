# -*- coding: utf-8 -*-
"""SGCCI Cycle 2 Unit Tests: Method Signature V2, 4-Class Equivalence & Opt-In Novelty Continuation."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT / "backend/scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_agci_benchmark_corpus as BG  # noqa: E402
from fractions import Fraction  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.geometry.metric import Metric  # noqa: E402
from app.simulation.construction.graph import ConstructionNode, ConstructionProofGraph  # noqa: E402
from app.simulation.construction.objects import ConstructionObject  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    canonical_method_signature_v2,
    classify_method_equivalence,
)


def _node(
    nid: str,
    op: str | None,
    inputs: dict[str, str],
    out: tuple[str, ...],
    slots: dict[str, str] | None = None,
    *,
    ntype: str = "CONSTRUCTION",
    extra_ctx: dict | None = None,
) -> ConstructionNode:
    ctx: dict = {"inputs": dict(inputs), "params": {}}
    if slots:
        ctx["slot_objects"] = dict(slots)
    if extra_ctx:
        ctx.update(extra_ctx)
    return ConstructionNode(
        node_id=nid,
        node_type=ntype,  # type: ignore[arg-type]
        geometric_object_type="point3",
        object_refs=tuple(inputs.values()) + out,
        geometry_context=ctx,
        source_fact_refs=(),
        producing_operation_id=op,
        input_object_ids=tuple(inputs.values()),
        preconditions=(),
        derived_constraints=(),
        output_objects=out,
        dependency_ids=(),
        verification_status="VERIFIED",
        verification_evidence={},
    )


def _obj(oid: str, origin: str, kind: str, key: str) -> ConstructionObject:
    return ConstructionObject(
        object_id=oid,
        origin=origin,  # type: ignore[arg-type]
        object_kind=kind,  # type: ignore[arg-type]
        canonical_geom_key=key,
        label=oid,
        exact_value=None,
    )


def _make_synthetic_pg(
    *,
    swap_comm_plane: bool = False,
    reorder_independent: bool = False,
    aux_choice: str = "B",
    use_distinct_op: bool = False,
    rename_map: dict[str, str] | None = None,
) -> ConstructionProofGraph:
    rm = rename_map or {}
    rn = lambda x: rm.get(x, x)  # noqa: E731
    objs = {
        rn("S"): _obj(rn("S"), "GIVEN_OBJECT", "point3", "pt(0,0,5)"),
        rn("A"): _obj(rn("A"), "GIVEN_OBJECT", "point3", "pt(0,0,0)"),
        rn("B"): _obj(rn("B"), "GIVEN_OBJECT", "point3", "pt(4,0,0)"),
        rn("C"): _obj(rn("C"), "GIVEN_OBJECT", "point3", "pt(0,4,0)"),
        rn("pl_abc"): _obj(rn("pl_abc"), "AUXILIARY_CONSTRUCTION", "plane3", "pl(0,0,1,0)"),
        rn("M1"): _obj(rn("M1"), "AUXILIARY_CONSTRUCTION", "point3", f"pt({aux_choice}_mid)"),
        rn("H1"): _obj(rn("H1"), "AUXILIARY_CONSTRUCTION", "point3", "pt(0,0,0)"),
    }
    given_nodes = [
        _node(f"g_{rn(p)}", None, {}, (rn(p),), ntype="GIVEN")
        for p in ("S", "A", "B", "C")
    ]
    pl_in = {"a": rn("C"), "b": rn("A"), "c": rn("B")} if swap_comm_plane else {"a": rn("A"), "b": rn("B"), "c": rn("C")}
    n_pl = _node("s1", "op.plane_through_three_points", pl_in, (rn("pl_abc"),), {"plane": rn("pl_abc")})
    mid_op = "op.three_perp_altitude" if use_distinct_op else "op.midpoint_segment"
    n_mid = _node("s2", mid_op, {"a": rn("A"), "b": rn(aux_choice)}, (rn("M1"),), {"midpoint": rn("M1")})
    n_proj = _node("s3", "op.project_point_to_plane", {"point": rn("S"), "plane": rn("pl_abc")}, (rn("H1"),), {"foot": rn("H1")})
    steps = [n_mid, n_pl, n_proj] if reorder_independent else [n_pl, n_mid, n_proj]
    n_goal = _node(
        "goal_1",
        "goal.distance_point_plane",
        {"point": rn("S"), "plane": rn("pl_abc"), "foot": rn("H1")},
        (rn("kq"),),
        ntype="GOAL",
        extra_ctx={"goal_kind": "distance_point_plane", "operands": {"point": rn("S"), "plane": [rn("A"), rn("B"), rn("C")]}},
    )
    id_metric = Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )
    return ConstructionProofGraph(
        graph_id="SYNTH_V2",
        nodes=tuple(given_nodes + steps + [n_goal]),
        objects=objs,
        goal_node_ids=("goal_1",),
        chart_metric=id_metric,
        length_unit="a",
    )


def test_canonical_method_signature_v2_invariances_and_4class_equivalence():
    base = _make_synthetic_pg()
    renamed = _make_synthetic_pg(rename_map={"S": "Z1", "A": "Z2", "B": "Z3", "C": "Z4", "pl_abc": "p_z", "M1": "m_z", "H1": "h_z", "kq": "k_z"})
    assert canonical_method_signature_v2(base) == canonical_method_signature_v2(renamed)

    # Identical core method
    lbl_id, _ = classify_method_equivalence(base, _make_synthetic_pg())
    assert lbl_id == "IDENTICAL_CORE_METHOD"

    # Trivial reordering / commutative slot swap
    lbl_sw, _ = classify_method_equivalence(base, _make_synthetic_pg(swap_comm_plane=True))
    lbl_ro, _ = classify_method_equivalence(base, _make_synthetic_pg(reorder_independent=True))
    assert lbl_sw == "TRIVIAL_REORDERING"
    assert lbl_ro == "TRIVIAL_REORDERING"

    # Equivalent auxiliary permutation (symmetric choice B vs C with same DAG structure, distinct aux coord key)
    lbl_eq, _ = classify_method_equivalence(base, _make_synthetic_pg(aux_choice="C"))
    assert lbl_eq == "EQUIVALENT_AUXILIARY_PERMUTATION"

    # Genuinely distinct method
    lbl_dist, _ = classify_method_equivalence(base, _make_synthetic_pg(use_distinct_op=True))
    assert lbl_dist == "GENUINELY_DISTINCT_METHOD"


def test_enable_method_novelty_continuation_opt_in_and_stage_a_preservation():
    sp = BG._rect_pyr(
        "TEST_NOVELTY_01",
        "t",
        101,
        127,
        149,
        0,
        0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "t",
    )
    it = BG.hydrate_agci_spec(sp)
    planner = DynamicConstructionPlanner(mode="v2")
    base_b = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=150, max_candidate_operators=400, max_wall_clock_ms=1500.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    nov_b = replace(base_b, enable_method_novelty_continuation=True)
    r0 = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=base_b)
    r1 = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=nov_b)
    assert r0.status == "GOAL_VERIFIED" and r1.status == "GOAL_VERIFIED"
    assert r0.plans[0].answer == r1.plans[0].answer
    assert r0.plans[0].score_tuple == r1.plans[0].score_tuple
    assert len(r1.plans) >= len(r0.plans)
