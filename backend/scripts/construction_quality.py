# -*- coding: utf-8 -*-
"""Direct construction sequence quality evaluator for RQ1 and RQ2 quality preservation.

Evaluates:
1. Goal attainment & explicit failure classification
2. Exact geometric validity via uncached L0-L4 replay (strict_node_replay=True, replay_cache=None)
3. Dependency consistency (acyclicity, strict topological precedence, causal input provenance)
4. Construction completeness (zero unresolved pending items, all goals witnessed on backward closure)
5. Mathematical redundancy (unused nodes/auxiliaries, duplicate geometry, leave-one-out step necessity removal test)
   distinct from pedagogical presentation steps
6. Four separated construction lengths (internal op count, mathematical step count, aux object count, presentation steps)
7. Method diversity across candidate plans (canonical_method_signature_v2, theorem families)
"""
from __future__ import annotations

from collections import Counter
from typing import Any

from app.simulation.construction import (
    graph as GR,
    operators as OP,
    presentation_adapter as PA,
    verifier as VR,
)


def classify_failure_stage(result: Any) -> str:
    """Map DynamicPlannerResult failure codes cleanly onto the locked protocol failure taxonomy."""
    status = str(getattr(result, "status", "") or "")
    fcode = str(getattr(result, "failure_code", "") or "")
    fdetail = str(getattr(result, "failure_detail", "") or "").lower()
    if status in ("GOAL_VERIFIED", "BEST_FOUND_UNDER_DEFINED_BUDGET"):
        return "none"
    if fcode == "UNSUPPORTED_OPERATOR" or "unsupported" in status.lower():
        return "unsupported_goal" if "goal kind" in fdetail else "operator_coverage"
    if fcode in ("CONTRADICTORY_CONSTRAINTS", "NON_POSITIVE_DIMENSION", "DEGENERATE_COINCIDENT_POINTS", "DEGENERATE_COLLINEAR_POINTS", "DEGENERATE_CONSTRUCTION"):
        return "invalid_geometry"
    if fcode in ("MISSING_PRECONDITION", "MISSING_DIMENSION"):
        return "missing_prerequisite"
    if fcode in ("SEARCH_TIMEOUT", "SEARCH_RESOURCE_LIMIT", "NO_PLAN_FOUND_WITHIN_BUDGET"):
        return "search_budget"
    if fcode in ("VERIFICATION_FAILED", "UNVERIFIED_CONSTRUCTION", "SCENE3D_CONTINUITY_FAILED", "EXACT_DOMAIN_EXCEEDED"):
        return "verification_failure"
    if fcode in ("CYCLIC_DEPENDENCY",):
        return "dependency_inconsistency"
    return "structured_input_error"


def check_dependency_and_completeness(
    proof_graph: GR.ConstructionProofGraph,
    goal_specs: tuple[OP.GoalSpec, ...],
) -> dict[str, Any]:
    """Verify DAG acyclicity, causal input-before-use ordering, zero dangling refs, and goal closure."""
    dag_rep = GR.validate_construction_graph(
        proof_graph,
        require_verified_goal_closure=True,
        allow_unused_nodes=True,
        allow_duplicate_geometry=False,
    )
    by_id = proof_graph.node_map()
    topo = dag_rep.topological_node_order
    pos = {nid: idx for idx, nid in enumerate(topo)}
    strict_precedence_ok = bool(dag_rep.valid and len(topo) == len(proof_graph.nodes))
    dangling_refs: list[str] = []
    if strict_precedence_ok:
        for nid in topo:
            nd = by_id[nid]
            for dep in nd.dependency_ids:
                if dep not in pos or pos[dep] >= pos[nid]:
                    strict_precedence_ok = False
                    dangling_refs.append(f"{nid}<-{dep}")
            dep_closure = set(GR.trace_dependencies(proof_graph, (nid,))) - {nid}
            for oid in nd.input_object_ids:
                obj = proof_graph.objects.get(oid)
                if obj is None or not obj.supporting_node_id or obj.supporting_node_id not in pos:
                    strict_precedence_ok = False
                    dangling_refs.append(f"{nid}:obj({oid})")
                elif pos[obj.supporting_node_id] >= pos[nid] or obj.supporting_node_id not in dep_closure:
                    strict_precedence_ok = False
                    dangling_refs.append(f"{nid}:causal({oid}@{obj.supporting_node_id})")

    goal_nodes = [n for n in proof_graph.nodes if n.node_type == "GOAL"]
    resolved_goal_kinds = Counter(str((gn.geometry_context or {}).get("goal_kind") or "") for gn in goal_nodes)
    expected_goal_kinds = Counter(g.goal_kind for g in goal_specs)
    completeness_ok = (
        strict_precedence_ok
        and len(goal_nodes) == len(goal_specs)
        and resolved_goal_kinds == expected_goal_kinds
        and all(gn.verification_status == "VERIFIED" for gn in goal_nodes)
    )
    return {
        "dag_valid": bool(dag_rep.valid),
        "dag_acyclic": GR.ERR_CYCLIC not in dag_rep.failure_codes,
        "strict_causal_precedence": strict_precedence_ok,
        "dangling_refs": dangling_refs,
        "construction_completeness_passed": completeness_ok,
        "unused_node_ids_raw": list(dag_rep.unused_node_ids),
        "duplicate_geom_groups": [list(g) for g in dag_rep.duplicate_construction_groups],
    }


def evaluate_mathematical_redundancy(
    proof_graph: GR.ConstructionProofGraph,
    chart_metric: Any,
    goal_specs: tuple[OP.GoalSpec, ...],
) -> dict[str, Any]:
    """Audit mathematical redundancy: unused nodes, unused auxiliaries, duplicates, and step removal test.

    Strictly distinguishes mathematical redundancy on the `ConstructionProofGraph` from pedagogical
    readability steps in `PresentationStepGraph`.
    """
    pruned = GR.prune_to_goal_closure(proof_graph)
    raw_unused = GR.find_unused_nodes(proof_graph)
    dup_groups = GR.detect_duplicate_constructions(pruned)

    # Identify auxiliary objects never consumed as inputs by any node inside the pruned goal closure
    consumed_by_non_given: set[str] = set()
    consumed_nodes: set[str] = set()
    for nd in pruned.nodes:
        if nd.node_type in ("CONSTRUCTION", "DERIVED_RELATION", "GOAL"):
            consumed_by_non_given.update(nd.input_object_ids)
            if nd.node_type == "GOAL":
                consumed_by_non_given.update(nd.object_refs)
    for oid in consumed_by_non_given:
        obj = pruned.objects.get(oid)
        if obj is not None and obj.supporting_node_id:
            consumed_nodes.add(obj.supporting_node_id)

    unused_aux_ids = sorted(
        oid
        for oid, obj in pruned.objects.items()
        if obj.origin == "AUXILIARY_CONSTRUCTION" and oid not in consumed_by_non_given
    )
    unconsumed_step_aux_ids = sorted(
        oid
        for oid in unused_aux_ids
        if (pruned.objects[oid].supporting_node_id or "") not in consumed_nodes
    )

    # Precompute topological order and verified relations per node once via exact operator replay
    by_id = pruned.node_map()
    dag_check = GR.validate_construction_graph(pruned, require_verified_goal_closure=False, allow_unused_nodes=True, allow_duplicate_geometry=True)
    topo_order = list(dag_check.topological_node_order) if dag_check.topological_node_order else [n.node_id for n in pruned.nodes]
    node_rels_cache: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {}
    for nid in topo_order:
        nd = by_id.get(nid)
        if nd is None or nd.node_type not in ("CONSTRUCTION", "DERIVED_RELATION"):
            continue
        op_id = nd.producing_operation_id or ""
        inp_map = (nd.geometry_context or {}).get("inputs")
        if not isinstance(inp_map, dict) or not op_id:
            continue
        try:
            inputs_ex = {slot: pruned.objects[oid].exact_value for slot, oid in inp_map.items()}
            params = dict((nd.geometry_context or {}).get("params") or {})
            re_res = OP.execute_operator(op_id, inputs_ex, params, chart_metric)
            nrels: list[tuple[str, tuple[str, ...]]] = []
            for rk, rops, sym in re_res.get("relations", ()):
                nrels.append((str(rk), tuple(sorted(rops)) if sym else tuple(rops)))
            node_rels_cache[nid] = tuple(nrels)
        except Exception:
            node_rels_cache[nid] = ()

    goal_nodes_pruned = [n for n in pruned.nodes if n.node_type == "GOAL"]

    # Leave-one-out necessity / removal test over CONSTRUCTION & DERIVED_RELATION nodes in pruned closure
    math_nodes = [n for n in pruned.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION")]
    dependents: dict[str, set[str]] = {n.node_id: set() for n in pruned.nodes}
    for n in pruned.nodes:
        for dep in n.dependency_ids:
            if dep in dependents:
                dependents[dep].add(n.node_id)
        for oid in n.input_object_ids:
            obj = pruned.objects.get(oid)
            if obj is not None and obj.supporting_node_id in dependents and obj.supporting_node_id != n.node_id:
                dependents[obj.supporting_node_id].add(n.node_id)

    removable_all: list[dict[str, Any]] = []
    removable_non_pending: list[dict[str, Any]] = []
    for candidate in math_nodes:
        # Collect forward transitive closure of non-GOAL nodes that depend on candidate
        dropped = {candidate.node_id}
        stack = [candidate.node_id]
        while stack:
            u = stack.pop()
            for v in dependents.get(u, ()):
                if v not in dropped and by_id[v].node_type != "GOAL":
                    dropped.add(v)
                    stack.append(v)

        sub_nodes = tuple(n for n in pruned.nodes if n.node_id not in dropped and n.node_type != "GOAL")
        sub_objs_ids = {
            oid
            for n in sub_nodes
            for oid in (*n.output_objects, *n.object_refs)
            if oid in pruned.objects and (pruned.objects[oid].supporting_node_id or "") not in dropped
        }
        # Only GIVEN or remaining CONSTRUCTION objects exist
        pts = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "point3"}
        lns = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "line3"}
        pls = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "plane3"}
        segs = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "segment3"}
        secs = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "section"}
        sols = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "solid"}
        sphs = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "sphere3"}
        cirs = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "circle3"}
        cs = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "curved_solid3"}
        csecs = {oid: pruned.objects[oid].exact_value for oid in sub_objs_ids if pruned.objects[oid].object_kind == "curved_section3"}
        key_to_ids: dict[str, list[str]] = {}
        for oid in sorted(sub_objs_ids):
            key_to_ids.setdefault(pruned.objects[oid].canonical_geom_key, []).append(oid)

        # Replay relations produced strictly by surviving GIVEN and surviving CONSTRUCTION nodes
        rels_set: set[tuple[str, tuple[str, ...]]] = set(
            VR._replay_given_relations(
                {oid: pruned.objects[oid] for oid in sub_objs_ids if pruned.objects[oid].origin == "GIVEN_OBJECT"},
                chart_metric,
            )
        )
        for n in sub_nodes:
            rels_set.update(node_rels_cache.get(n.node_id, ()))

        all_goals_still_ok = True
        check_specs: list[tuple[OP.GoalSpec, dict[str, Any]]] = []
        if goal_nodes_pruned:
            for gn in goal_nodes_pruned:
                gctx = gn.geometry_context or {}
                if "operands" in gctx and "goal_kind" in gctx:
                    gs_use = OP.GoalSpec(
                        goal_kind=str(gctx["goal_kind"]),
                        operands=dict(gctx["operands"]),
                        length_unit=str(gctx.get("length_unit") or pruned.length_unit or "a"),
                    )
                    aliases_use = dict(gctx.get("label_aliases") or (pruned.metadata or {}).get("label_aliases") or {})
                    check_specs.append((gs_use, aliases_use))
        if not check_specs:
            aliases_def = dict((pruned.metadata or {}).get("label_aliases") or {})
            check_specs = [(gs, aliases_def) for gs in goal_specs]

        for gs_u, aliases_u in check_specs:
            try:
                ev = OP.evaluate_goal_if_witnessed(
                    gs_u,
                    points_by_id=pts,
                    lines_by_id=lns,
                    planes_by_id=pls,
                    segments_by_id=segs,
                    sections_by_id=secs,
                    solids_by_id=sols,
                    spheres_by_id=sphs,
                    circles_by_id=cirs,
                    curved_solids_by_id=cs,
                    curved_sections_by_id=csecs,
                    relations=frozenset(rels_set),
                    key_to_ids=key_to_ids,
                    chart_metric=chart_metric,
                    label_aliases=aliases_u,
                    compute_scalar_answer=False,
                )
            except Exception:
                ev = None
            if ev is None or not ev.get("witness_verified"):
                all_goals_still_ok = False
                break

        if all_goals_still_ok:
            is_pend = bool((candidate.geometry_context or {}).get("pending_id")) or any(
                str(r).startswith("pending:") for r in candidate.source_fact_refs
            )
            info = {
                "node_id": candidate.node_id,
                "operator_id": candidate.producing_operation_id,
                "is_pending_obligation": is_pend,
                "dropped_node_count": len(dropped),
            }
            removable_all.append(info)
            if not is_pend:
                removable_non_pending.append(info)

    return {
        "raw_unused_node_count": len(raw_unused),
        "unused_aux_object_count": len(unused_aux_ids),
        "unused_aux_object_ids": unused_aux_ids,
        "unconsumed_step_aux_object_count": len(unconsumed_step_aux_ids),
        "unconsumed_step_aux_object_ids": unconsumed_step_aux_ids,
        "duplicate_geom_group_count": len(dup_groups),
        "math_step_count": len(math_nodes),
        "removable_math_step_count": len(removable_all),
        "removable_non_pending_step_count": len(removable_non_pending),
        "removable_steps": removable_all,
    }


def evaluate_case_construction_quality(
    frame: Any,
    goal_specs: tuple[OP.GoalSpec, ...],
    result: Any,
    *,
    expected_positive: bool = True,
    run_removal_test: bool = True,
) -> dict[str, Any]:
    """Compute complete RQ1 + RQ2 quality record for one `(case, arm)` execution."""
    solved = result.status in ("GOAL_VERIFIED", "BEST_FOUND_UNDER_DEFINED_BUDGET") and bool(result.plans)
    if not solved:
        fstage = classify_failure_stage(result)
        return {
            "expected_positive": expected_positive,
            "solved": False,
            "status": str(result.status),
            "failure_code": result.failure_code,
            "failure_stage": fstage,
            "safe_negative_refusal": (not expected_positive),
            "wrong_served_negative": False,
            "goal_attained_valid": False,
            "l0_l4_uncached_passed": False,
            "dag_acyclic": None,
            "strict_causal_precedence": None,
            "construction_completeness_passed": False,
            "internal_operator_count": 0,
            "math_construction_step_count": 0,
            "auxiliary_object_count": 0,
            "educational_presentation_step_count": 0,
            "raw_unused_node_count": 0,
            "unused_aux_object_count": 0,
            "unconsumed_step_aux_object_count": 0,
            "duplicate_geom_group_count": 0,
            "removable_math_step_count": 0,
            "removable_non_pending_step_count": 0,
            "raw_plan_count": 0,
            "distinct_canonical_sig_v2_count": 0,
            "distinct_theorem_family_count": 0,
            "trivial_variant_collisions": 0,
            "best_plan_sig_v2": None,
            "best_plan_theorem_family": None,
        }

    best = result.plans[0]
    pg = best.proof_graph
    pres = best.presentation_graph
    sc = PA.compile_proof_graph_to_scene3d(frame, pg, pres)
    rep = VR.verify_full_proof_and_scene(
        pg,
        frame.chart_metric,
        scene3d=sc,
        strict_node_replay=True,
        replay_cache=None,
    )
    dep_comp = check_dependency_and_completeness(pg, goal_specs)
    if run_removal_test:
        red = evaluate_mathematical_redundancy(pg, frame.chart_metric, goal_specs)
    else:
        pruned = GR.prune_to_goal_closure(pg)
        math_nodes = [n for n in pruned.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION")]
        red = {
            "raw_unused_node_count": len(GR.find_unused_nodes(pg)),
            "unused_aux_object_count": 0,
            "unconsumed_step_aux_object_count": 0,
            "duplicate_geom_group_count": len(GR.detect_duplicate_constructions(pruned)),
            "math_step_count": len(math_nodes),
            "removable_math_step_count": None,
            "removable_non_pending_step_count": None,
        }

    sigs_v2 = [PA.canonical_method_signature_v2(pl.proof_graph, goal_specs) for pl in result.plans]
    fams = [PA._method_theorem_family(pl.proof_graph) for pl in result.plans]
    distinct_sigs = len(set(sigs_v2))
    aux_in_closure = len([
        o for o in GR.prune_to_goal_closure(pg).objects.values()
        if o.origin == "AUXILIARY_CONSTRUCTION"
    ])
    valid_attained = bool(rep.passed and dep_comp["construction_completeness_passed"])

    return {
        "expected_positive": expected_positive,
        "solved": True,
        "status": str(result.status),
        "failure_code": None,
        "failure_stage": "none",
        "safe_negative_refusal": False,
        "wrong_served_negative": (not expected_positive),
        "goal_attained_valid": bool(expected_positive and valid_attained),
        "l0_l4_uncached_passed": bool(rep.passed),
        "l0_l4_failure_code": rep.failure_code,
        "dag_acyclic": dep_comp["dag_acyclic"],
        "strict_causal_precedence": dep_comp["strict_causal_precedence"],
        "construction_completeness_passed": dep_comp["construction_completeness_passed"],
        "internal_operator_count": len(best.operator_lineage),
        "math_construction_step_count": int(red["math_step_count"]),
        "auxiliary_object_count": aux_in_closure,
        "educational_presentation_step_count": len(pres.steps),
        "raw_unused_node_count": int(red["raw_unused_node_count"]),
        "unused_aux_object_count": int(red["unused_aux_object_count"]),
        "unconsumed_step_aux_object_count": int(red["unconsumed_step_aux_object_count"]),
        "duplicate_geom_group_count": int(red["duplicate_geom_group_count"]),
        "removable_math_step_count": red["removable_math_step_count"],
        "removable_non_pending_step_count": red["removable_non_pending_step_count"],
        "raw_plan_count": len(result.plans),
        "distinct_canonical_sig_v2_count": distinct_sigs,
        "distinct_theorem_family_count": len(set(fams)),
        "trivial_variant_collisions": len(result.plans) - distinct_sigs,
        "best_plan_sig_v2": sigs_v2[0],
        "best_plan_theorem_family": fams[0],
    }
