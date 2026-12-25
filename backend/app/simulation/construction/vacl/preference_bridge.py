# -*- coding: utf-8 -*-
"""What Model 2 may learn from one verified teacher edit.

Model 2 only ranks the moves the planner offers at a state. So an edit teaches something exactly when:
- the object the teacher builds (compared by exact value, never by wording) is what one of those moves builds, and
- the goal is still reached after that move, with the move used by the solution.
Then the teacher's move is preferred to the move the plan made there. A shorter plan is never preferred to the teacher's
choice. A step reported as redundant teaches something only when the goal is reached from the same state without it.
Everything else keeps a reason and stays diagnostic: a gap of the planner, a matter of order or wording, a wrong step.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import heapq
import itertools
import time
from typing import Any
import uuid

from app.simulation.geometry import metric as M
from app.simulation.geometry_functions.step_editor import _exact_values_equivalent, _hydrate_object_value

from ..graph import topological_order_safe
from ..operators import GoalSpec, evaluate_goal_if_witnessed
from ..planner import (
    SearchBudget,
    _apply_candidate_step,
    _collect_typed_views,
    _compute_heuristic,
    _generate_candidates,
)
from ..prerequisites import compute_dependency_aware_heuristic
from ..state import InitialGeometryFrame, PlannerSearchState, make_initial_search_state, materialize_proof_graph_from_state
from .. import policy as P
from .edit_bridge import ConstructionEditContext, VerifiedFeedbackOutcome
from .schema import AUTHORIZED_TRAINING_ROLES, PreferenceSampleRecord, canonical_sha256


def goal_aware_state_signature(state: PlannerSearchState, goal_specs: tuple[GoalSpec, ...]) -> str:
    """Canonical state signature parameterized by exact goal_specs to prevent cross-goal collisions."""
    return canonical_sha256({
        "state_sig": state.canonical_state_signature(),
        "goals": sorted(
            [{"gk": g.goal_kind, "ops": dict(sorted((g.operands or {}).items()))} for g in goal_specs],
            key=lambda x: (str(x["gk"]), str(x["ops"])),
        ),
    })

REL98_COLS: tuple[int, ...] = tuple(P.V5_FEATURE_INDEX[name] for name in P.V5_RELATIONAL_FEATURE_NAMES)
assert len(REL98_COLS) == 98


@dataclass(frozen=True)
class CounterfactualResult:
    """Bounded exact-kernel pure-M0 continuation outcome for one candidate action."""

    outcome_raw: str  # SOLVED | PROVEN_DEAD_END | REJECTED_INVALID | BUDGET_EXHAUSTED_CONTINUATION
    solved: bool
    hit_budget: bool
    rem_ops: int | None
    total_ops: int | None
    aux_count: int | None
    rem_expansions: int
    rem_cand_evals: int
    wall_ms: float
    verified_answer: str | None
    scalar_obj: float | None
    used_action_ids: tuple[str, ...] = ()  # the moves the solution rests on, detours left out
    built_values: tuple[Any, ...] = ()  # exact values those moves build

    def summary(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if k != "built_values"}


_STAGE_CTX: dict[str, Any] = {
    "solutions_found": 0,
    "max_plans": 3,
    "expanded_states": 0,
    "max_expanded_states": 250,
    "accepted_op_counts": {},
    "accepted_method_families": (),
}


def _cand_action_id(cand: dict[str, Any]) -> str:
    ins = ",".join(f"{k}={v}" for k, v in sorted((cand.get("inputs") or {}).items()))
    return f"{cand.get('operator_id')}({ins})"


def _node_action_id(node: Any) -> str:
    return _cand_action_id({"operator_id": node.producing_operation_id, "inputs": (node.geometry_context or {}).get("inputs")})


def _apply(state: PlannerSearchState, frame: InitialGeometryFrame, cand: dict[str, Any], step_seq: int) -> PlannerSearchState | None:
    try:
        return _apply_candidate_step(
            state,
            frame,
            operator_id=cand["operator_id"],
            input_id_map=cand["inputs"],
            output_label_overrides=cand.get("overrides"),
            params=cand.get("params"),
            pending_resolved_id=cand.get("pending_id"),
            origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
            learner_hint=str(cand.get("hint") or ""),
            step_seq=step_seq,
        )
    except Exception:
        return None


def recover_pre_action_state(
    ctx: ConstructionEditContext,
    target_node_id: str | None,
) -> tuple[PlannerSearchState, dict[str, Any]]:
    """Deterministically replay verified ProofGraph nodes strictly preceding `target_node_id`."""
    cur = make_initial_search_state(ctx.frame)
    order = topological_order_safe(ctx.proof_graph)
    node_map = ctx.proof_graph.node_map()
    replayed_nodes: list[str] = []

    with M.using(ctx.frame.chart_metric):
        for step_seq, nid in enumerate(order, start=1):
            if target_node_id and nid == target_node_id:
                break
            nd = node_map.get(nid)
            if nd is None or nd.node_type not in ("CONSTRUCTION", "DERIVED_RELATION"):
                continue
            op_id = nd.producing_operation_id
            if not op_id:
                continue
            gctx = nd.geometry_context or {}
            inputs = dict(gctx.get("inputs") or {})
            if not inputs:
                # Reconstruct slot names from OPERATOR_SPECS input ordering when omitted
                continue
            slot_objects = dict(gctx.get("slot_objects") or {})
            output_overrides = gctx.get("output_overrides") or slot_objects or None
            pending_id = gctx.get("pending_id")
            if pending_id is None and cur.pending:
                cand_targets = set(nd.output_objects or ()) | set(slot_objects.values())
                for pend in cur.pending:
                    if pend.output_label in cand_targets or (pend.operator_id == op_id and dict(pend.input_refs or {}) == inputs):
                        pending_id = pend.req_id
                        break
            node_origin = gctx.get("origin")
            if not node_origin:
                if nd.output_objects and nd.output_objects[0] in ctx.proof_graph.objects:
                    node_origin = ctx.proof_graph.objects[nd.output_objects[0]].origin
                else:
                    node_origin = "DERIVED_OBJECT" if pending_id else "AUXILIARY_CONSTRUCTION"
            nxt = _apply_candidate_step(
                cur,
                ctx.frame,
                operator_id=op_id,
                input_id_map=inputs,
                output_label_overrides=output_overrides,
                params=gctx.get("params"),
                pending_resolved_id=pending_id,
                origin=str(node_origin),
                learner_hint=str((nd.scene3d_render_hints or {}).get("learner_text") or ""),
                step_seq=step_seq,
            )
            if nxt is not None:
                cur = nxt
                replayed_nodes.append(nid)

    return cur, {
        "target_node_id": target_node_id,
        "replayed_node_ids": replayed_nodes,
        "pre_action_state_sig": cur.canonical_state_signature(),
        "goal_aware_state_sig": goal_aware_state_signature(cur, ctx.goal_specs),
        "pre_action_depth": int(cur.depth),
    }


def mine_state_candidates(
    state: PlannerSearchState,
    frame: InitialGeometryFrame,
    goal_specs: tuple[GoalSpec, ...],
) -> tuple[list[GoalSpec], list[dict[str, Any]]]:
    """Enumerate valid Model 2 candidates via `planner._generate_candidates` (zero oracle input)."""
    tv = _collect_typed_views(state)
    pts, lns, pls, segs, secs, sols = tv
    sph_ = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "sphere3"}
    cir_ = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "circle3"}
    cs_ = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "curved_solid3"}
    csec_ = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "curved_section3"}
    rels = set(state.relations)
    ktid = {k: list(v) for k, v in state.key_to_ids.items()}

    unmet = [
        gs
        for gs in goal_specs
        if evaluate_goal_if_witnessed(
            gs,
            points_by_id=pts,
            lines_by_id=lns,
            planes_by_id=pls,
            segments_by_id=segs,
            sections_by_id=secs,
            solids_by_id=sols,
            spheres_by_id=sph_,
            circles_by_id=cir_,
            curved_solids_by_id=cs_,
            curved_sections_by_id=csec_,
            relations=rels,
            key_to_ids=ktid,
            chart_metric=frame.chart_metric,
            label_aliases=state.label_aliases,
        )
        is None
    ]
    if not unmet:
        return [], []
    seen_ck: set[str] = set()
    cands: list[dict[str, Any]] = []
    for ag in unmet:
        for cand in _generate_candidates(state, frame, ag, mode="v2", typed_views=tv, enable_advanced_compositions=True):
            ck = f"{cand['operator_id']}:{sorted((cand.get('inputs') or {}).items())}:{cand.get('pending_id')}"
            if ck not in seen_ck:
                seen_ck.add(ck)
                c = dict(cand)
                c.setdefault("goal_kind", ag.goal_kind)
                cands.append(c)
    return unmet, cands


def run_counterfactual_continuation(
    pre_state: PlannerSearchState,
    frame: InitialGeometryFrame,
    goal_specs: tuple[GoalSpec, ...],
    cand: dict[str, Any],
    *,
    max_expansions: int = SearchBudget.max_expanded_states,
    max_cand_ops: int = SearchBudget.max_candidate_operators,
    max_depth: int = SearchBudget.max_depth,
) -> CounterfactualResult:
    """Bounded exact-kernel pure-M0 counterfactual continuation from `(pre_state, cand)`."""
    t0 = time.perf_counter()
    with M.using(frame.chart_metric):
        child = _apply(pre_state, frame, cand, int(pre_state.depth) + 1)
        if child is None:
            return CounterfactualResult(
                outcome_raw="REJECTED_INVALID",
                solved=False,
                hit_budget=False,
                rem_ops=None,
                total_ops=None,
                aux_count=None,
                rem_expansions=0,
                rem_cand_evals=0,
                wall_ms=round((time.perf_counter() - t0) * 1000.0, 3),
                verified_answer=None,
                scalar_obj=None,
            )

        ctr = itertools.count(1)
        fq: list[tuple[float, int, PlannerSearchState]] = [
            (float(child.cost) + compute_dependency_aware_heuristic(child, goal_specs), next(ctr), child)
        ]
        vis = {child.canonical_state_signature()}
        exp = cand_evals = 0
        hit_budget = False
        while fq and exp < max_expansions and cand_evals < max_cand_ops:
            _, _, st = heapq.heappop(fq)
            exp += 1
            tv = _collect_typed_views(st)
            pts, lns, pls, segs, secs, sols = tv
            sph_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "sphere3"}
            cir_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "circle3"}
            cs_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_solid3"}
            csec_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_section3"}
            rels = set(st.relations)
            ktid = {k: list(v) for k, v in st.key_to_ids.items()}
            solved_evals = []
            for gs in goal_specs:
                ev = evaluate_goal_if_witnessed(
                    gs,
                    points_by_id=pts,
                    lines_by_id=lns,
                    planes_by_id=pls,
                    segments_by_id=segs,
                    sections_by_id=secs,
                    solids_by_id=sols,
                    spheres_by_id=sph_,
                    circles_by_id=cir_,
                    curved_solids_by_id=cs_,
                    curved_sections_by_id=csec_,
                    relations=rels,
                    key_to_ids=ktid,
                    chart_metric=frame.chart_metric,
                    label_aliases=st.label_aliases,
                )
                if ev is None:
                    solved_evals = []
                    break
                solved_evals.append(ev)
            if solved_evals:
                rem_ops = int(st.depth - pre_state.depth)
                aux_c = int(st.aux_count)
                sobj = float(rem_ops) + 0.35 * float(aux_c) + 0.02 * float(exp)
                ans = solved_evals[0].get("answer")
                ans_txt = str(ans.get("text") if isinstance(ans, dict) else (ans or ""))
                solution = materialize_proof_graph_from_state(frame, st, goal_specs=goal_specs, goal_evals=tuple(solved_evals))
                return CounterfactualResult(
                    outcome_raw="SOLVED",
                    solved=True,
                    hit_budget=False,
                    rem_ops=rem_ops,
                    total_ops=int(st.depth),
                    aux_count=aux_c,
                    rem_expansions=exp,
                    rem_cand_evals=cand_evals,
                    wall_ms=round((time.perf_counter() - t0) * 1000.0, 3),
                    verified_answer=ans_txt,
                    scalar_obj=round(sobj, 6),
                    used_action_ids=tuple(_node_action_id(n) for n in solution.nodes),
                    built_values=tuple(
                        solution.objects[oid].exact_value for n in solution.nodes for oid in n.output_objects if oid in solution.objects
                    ),
                )
            if st.depth >= max_depth:
                hit_budget = True
                continue
            _, sub_cs = mine_state_candidates(st, frame, goal_specs)
            for s_i, sc in enumerate(sub_cs[:10]):
                if cand_evals >= max_cand_ops:
                    hit_budget = True
                    break
                cand_evals += 1
                nx = _apply(st, frame, sc, s_i + 1)
                if nx is not None:
                    ns = nx.canonical_state_signature()
                    if ns not in vis:
                        vis.add(ns)
                        heapq.heappush(fq, (float(nx.cost) + compute_dependency_aware_heuristic(nx, goal_specs), next(ctr), nx))

        is_ex = hit_budget or exp >= max_expansions or cand_evals >= max_cand_ops or bool(fq)
        return CounterfactualResult(
            outcome_raw="BUDGET_EXHAUSTED_CONTINUATION" if is_ex else "PROVEN_DEAD_END",
            solved=False,
            hit_budget=is_ex,
            rem_ops=None,
            total_ops=None,
            aux_count=None,
            rem_expansions=exp,
            rem_cand_evals=cand_evals,
            wall_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            verified_answer=None,
            scalar_obj=None,
        )


def _is(value: Any, others: Any) -> bool:
    return any(o is not None and type(o) is type(value) and _exact_values_equivalent(value, o) for o in others)


def _objects_the_teacher_builds(outcome: VerifiedFeedbackOutcome) -> list[Any]:
    """Exact values of what the edited step builds, in the order the teacher wrote it."""
    edit, scene = outcome.edit_result or {}, outcome.rebuilt_scene3d or {}
    summary = edit.get("dependency_summary") or {}
    ids = [edit.get("primary_target_id"), *(summary.get("edited_target_ids") or ()), *(summary.get("created_ids") or ())]
    by_id = {o["id"]: o for o in scene.get("objects") or () if o.get("id") in ids}
    by_name = {_name(o.get("notation")): o for o in by_id.values() if o.get("notation")}
    clauses = (edit.get("normalized_intent") or {}).get("clauses") or ()
    built = [by_name.get(_name(c.get("output_symbol"))) for c in clauses]
    if not any(built):
        built = [by_id.get(edit.get("primary_target_id"))]
    return [value for o in built if o is not None and (value := _hydrate_object_value(o, {})) is not None]


def _name(symbol: Any) -> str:
    return str(symbol or "").replace("′", "'").strip("() ")


def _where_the_teacher_departs(
    ctx: ConstructionEditContext, outcome: VerifiedFeedbackOutcome, moves: list[Any], step_moves: list[int]
) -> tuple[int, Any, str]:
    """`(index of the plan move, value the teacher builds instead, reason when there is none)`.

    `step_moves` build the edited step. What the teacher keeps of them moves the index on; the first object that is not
    one of them is where Model 2 would have had to choose differently.
    """
    objects = ctx.proof_graph.objects
    built_by = [[objects[oid].exact_value for oid in m.output_objects if oid in objects] for m in moves]
    first = step_moves[0]
    from_here_on = {oid for m in moves[first:] for oid in m.output_objects}
    known = [o.exact_value for oid, o in objects.items() if oid not in from_here_on]
    at, only_order = first, False
    for value in _objects_the_teacher_builds(outcome):
        kept = next((i for i in step_moves if _is(value, built_by[i])), None)
        if kept is not None:
            at = max(at, kept + 1)
        elif at > first and any(_is(value, outputs) for outputs in built_by[at:]):
            only_order = True  # the plan builds it later; the order of steps on screen is not Model 2's decision
        elif not _is(value, known):
            return at, value, ""
    return at, None, "ONLY_THE_ORDER_DIFFERS" if only_order else "NO_NEW_CONSTRUCTION"


def extract_98d_preference_samples(
    ctx: ConstructionEditContext,
    outcome: VerifiedFeedbackOutcome,
    *,
    policy_for_scores: P.ConstructionPolicy | None = None,
) -> dict[str, Any]:
    """Preference pairs one verified edit supports, or the reason there is none (`excluded_reason`)."""
    vr = outcome.verified_record
    rcp = outcome.eligibility_receipt
    found: dict[str, Any] = {"preference_samples": [], "negative_fixtures": [], "excluded_reason": None, "state_recovered": False}

    def nothing(reason: str) -> dict[str, Any]:
        return {**found, "excluded_reason": reason}

    actor_role = str(outcome.raw_event.actor_role or "").strip().lower()
    if actor_role not in AUTHORIZED_TRAINING_ROLES or str(outcome.raw_event.source_kind or "").strip().lower() == "student_proposal":
        return nothing("STUDENT_TRAINING_DISABLED" if actor_role in ("student", "student_proposal") else "UNAUTHORIZED_TRAINING_ROLE")
    if vr.classification not in ("VERIFIED_CORRECTION", "REDUNDANT_STEP_REPORT", "VERIFIED_INVALID"):
        return nothing(rcp.exclusion_reason or vr.diagnostic_code or vr.classification)

    now_utc = datetime.now(timezone.utc).isoformat()
    if vr.classification == "VERIFIED_INVALID":
        # A wrong step is kept as a validation case; it never becomes a ranking pair
        found["negative_fixtures"] = [{
            "fixture_id": f"negfix_{uuid.uuid4().hex[:14]}",
            "feedback_id": vr.feedback_id,
            "actor_role": outcome.raw_event.actor_role,
            "problem_id": ctx.problem_id,
            "problem_group_key": ctx.problem_group_key,
            "proposed_action": vr.proposed_action,
            "diagnostic_code": vr.diagnostic_code,
            "created_at_utc": now_utc,
        }]
    if not (rcp.eligible and rcp.preference_training_eligible):
        return nothing(rcp.exclusion_reason or "NOT_ELIGIBLE")

    graph = ctx.proof_graph
    nodes = graph.node_map()
    moves = [n for nid in topological_order_safe(graph) if (n := nodes[nid]).node_type != "GOAL" and (n.geometry_context or {}).get("inputs")]
    targets = [graph.objects[t].supporting_node_id for t in (vr.original_action or {}).get("target_ids") or () if t in graph.objects]
    step_moves = [i for i, m in enumerate(moves) if m.node_id in targets]
    if not step_moves:  # drawn by the presentation layer (an edge, a named face), or given by the problem
        return nothing("STEP_NOT_DECIDED_BY_MODEL2")

    removal = vr.classification == "REDUNDANT_STEP_REPORT"
    first, wanted = step_moves[0], None
    with M.using(ctx.frame.chart_metric):
        if not removal:
            first, wanted, reason = _where_the_teacher_departs(ctx, outcome, moves, step_moves)
            if wanted is None:
                return nothing(reason)
        pre_state, recovery_meta = recover_pre_action_state(ctx, moves[first].node_id if first < len(moves) else None)
        found.update(state_recovered=True, recovery_meta=recovery_meta)
        unmet, cands = mine_state_candidates(pre_state, ctx.frame, ctx.goal_specs)
        actions = [_cand_action_id(c) for c in cands]
        plan_move = _node_action_id(moves[first]) if first < len(moves) else None
        if not unmet or plan_move not in actions:
            return nothing("NO_BRANCHING_DECISION_CONTEXT")

        built = {oid: graph.objects[oid].exact_value for m in moves for oid in m.output_objects if oid in graph.objects}
        step_builds = [built[oid] for i in step_moves for oid in moves[i].output_objects if oid in built]

        def is_an_option(cand: dict[str, Any]) -> bool:
            """Does this move build what the teacher asks for or, without the step, only what the plan builds anyway?"""
            child = _apply(pre_state, ctx.frame, cand, int(pre_state.depth) + 1)
            made = [o.exact_value for oid, o in child.objects.items() if oid not in pre_state.objects] if child is not None else []
            if not removal:
                return _is(wanted, made)
            return bool(made) and all(_is(v, built.values()) and not _is(v, step_builds) for v in made)

        options = [i for i, c in enumerate(cands) if actions[i] != plan_move and is_an_option(c)]
        if not options:
            return nothing("STEP_STILL_NEEDED_FOR_THE_GOAL" if removal else "PLANNER_ADMISSION_GAP")
        rollouts = {
            i: run_counterfactual_continuation(pre_state, ctx.frame, ctx.goal_specs, cands[i])
            for i in [*options[:12], actions.index(plan_move)]
        }
        solved = [i for i in options[:12] if rollouts[i].solved]
        if removal:
            solved = [i for i in solved if not any(_is(value, rollouts[i].built_values) for value in step_builds)]
            if not solved:
                return nothing("STEP_STILL_NEEDED_FOR_THE_GOAL")
            if len(solved) > 1:
                return nothing("SEVERAL_WAYS_WITHOUT_THE_STEP")
        elif not solved:
            return nothing("NO_SOLVED_COUNTERFACTUAL_WITHIN_BUDGET")
        else:
            solved = [i for i in solved if actions[i] in rollouts[i].used_action_ids]
            if not solved:
                return nothing("TEACHER_STEP_NOT_USED_BY_THE_GOAL")

        feats_v5 = P.candidate_features_v5_batch(
            pre_state, ctx.frame.chart_metric, ctx.goal_specs, unmet, cands,
            state_heuristic=_compute_heuristic(pre_state, ctx.goal_specs), stage_ctx=dict(_STAGE_CTX),
        )
    # Several moves can build the object the teacher asks for; the plainest of them speaks for the teacher
    pi, oi = min(solved, key=lambda i: float(rollouts[i].scalar_obj or 0.0)), actions.index(plan_move)
    feats_98 = {i: [float(feats_v5[i][col]) for col in REL98_COLS] for i in (pi, oi)}
    if feats_98[pi] == feats_98[oi]:
        return nothing("MODEL2_SEES_NO_DIFFERENCE")
    scores = policy_for_scores.score([feats_v5[pi], feats_v5[oi]]) if policy_for_scores is not None else [0.0, 0.0]

    state_sig = goal_aware_state_signature(pre_state, ctx.goal_specs)
    rp, ro = rollouts[pi], rollouts[oi]
    lifecycle = {
        "current_geometry_state": {
            "state_sig": pre_state.canonical_state_signature(),
            "goal_aware_state_sig": state_sig,
            "structural_fingerprint": ctx.problem_group_key,
            "problem_sha256": canonical_sha256(ctx.problem_text),
        },
        "goal": {"goal_kind": ctx.goal_specs[0].goal_kind, "operands": dict(ctx.goal_specs[0].operands)},
        "candidate_actions": [{"action_id": a, "op": c.get("operator_id"), "inputs": c.get("inputs")} for a, c in zip(actions, cands)],
        "feature_vectors": [feats_98[pi], feats_98[oi]],
        "policy_scores": [float(x) for x in scores],
        "selected_action": actions[oi] if scores[1] >= scores[0] else actions[pi],
        "state_transition": {"before": pre_state.canonical_state_signature(), "preferred_after_depth": int(pre_state.depth) + 1},
        "verification_result": {"l0_l4_passed": vr.l0_l4_passed, "kernel_verified": True, "failure_code": vr.diagnostic_code},
        "search_outcome": "GOAL_VERIFIED",
        "verified_alternative_trajectories": [{"action": actions[pi], "cost": rp.scalar_obj, "rem_ops": rp.rem_ops}],
        "plan_cost": float(rp.scalar_obj or 0.0),
        "failure_attribution": "POLICY_MISRANKING" if scores[1] >= scores[0] else "POLICY_AGREES_WITH_THE_TEACHER",
        "policy_artifact_identity": {
            "policy_id": ctx.active_model_id,
            "model_version": "c2",
            "schema_version": P.POLICY_ARTIFACT_SCHEMA,
            "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
            "sha256": ctx.active_weights_sha256,
            "operator_contract_hash": P.operator_contract_hash_v2(),
        },
    }
    found["preference_samples"] = [PreferenceSampleRecord(
        sample_id=f"ps_{uuid.uuid4().hex[:16]}",
        feedback_id=vr.feedback_id,
        verification_id=vr.verification_id,
        eligibility_receipt_id=rcp.receipt_id,
        problem_id=ctx.problem_id,
        problem_group_key=ctx.problem_group_key,
        structural_family=ctx.structural_family,
        verified_context_digest=canonical_sha256({
            "group": ctx.problem_group_key,
            "pre_sig": pre_state.canonical_state_signature(),
            "goals": [{"gk": g.goal_kind, "ops": g.operands} for g in ctx.goal_specs],
            "op_contract": P.operator_contract_hash_v2(),
        }),
        state_sig=state_sig,
        preferred_action_id=actions[pi],
        comparison_action_id=actions[oi],
        preference_semantic="STRICT_PREFERENCE",
        pair_evidence_kind="VERIFIED_STEP_NOT_NEEDED" if removal else "VERIFIED_TEACHER_CHOICE",
        margin_obj=1.0,
        feature_schema=P.POLICY_FEATURE_SCHEMA_V5,
        feature_names=tuple(P.V5_RELATIONAL_FEATURE_NAMES),
        preferred_features_98=tuple(feats_98[pi]),
        comparison_features_98=tuple(feats_98[oi]),
        preferred_features_v5_161=tuple(float(x) for x in feats_v5[pi]),
        comparison_features_v5_161=tuple(float(x) for x in feats_v5[oi]),
        preference_rationale={
            "preferred_outcome": rp.summary(),
            "comparison_outcome": ro.summary(),
            "feedback_classification": vr.classification,
            "actor_role": outcome.raw_event.actor_role,
        },
        verification_receipts={
            "verification_id": vr.verification_id,
            "verification_sig": vr.server_receipt_sig,
            "eligibility_receipt_id": rcp.receipt_id,
            "eligibility_sig": rcp.server_receipt_sig,
        },
        provenance={
            "source_kind": outcome.raw_event.source_kind,
            "candidate_space_validated": True,
            "extractor": "policy.candidate_features_v5_batch",
        },
        lifecycle_13_fields=lifecycle,
        training_permission=outcome.raw_event.training_permission,
        source_model_id=ctx.active_model_id,
        source_weights_sha256=ctx.active_weights_sha256,
        source_actor_digest=outcome.raw_event.actor_digest,
        revision_id=ctx.revision_id,
        created_at_utc=now_utc,
        train_pair_weight=1.0,
    )]
    return found
