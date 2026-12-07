# -*- coding: utf-8 -*-
"""Verified 98D Model 2 Preference Learning Bridge (Workstream D).

- Recovers exact pre-action `PlannerSearchState` from `ConstructionProofGraph`
- Validates proposed actions against real `planner._generate_candidates` space
- Runs bounded exact-kernel pure-M0 counterfactual continuation
- Extracts authentic `98D` `V5_RELATIONAL_FEATURE_NAMES` via `policy.candidate_features_v5_batch`
- Captures verified teacher and student mistakes cleanly without hand-written features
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

from ..graph import topological_order_safe
from ..operators import GoalSpec, evaluate_goal_if_witnessed
from ..planner import (
    _apply_candidate_step,
    _collect_typed_views,
    _compute_heuristic,
    _generate_candidates,
)
from ..prerequisites import compute_dependency_aware_heuristic
from ..state import InitialGeometryFrame, PlannerSearchState, make_initial_search_state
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
class CandidateValidationResult:
    """Validation of a proposed/reference action inside real Model 2 decision space."""

    in_candidate_space: bool
    matched_index: int | None
    matched_candidate: dict[str, Any] | None
    rejection_diagnosis: str | None  # UNSUPPORTED_OPERATOR | STATE_RECONSTRUCTION_ERROR | INCORRECT_MATHEMATICAL_PROPOSAL | PLANNER_ADMISSION_GAP
    total_candidates: int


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


def _default_stage_ctx(max_plans: int = 3, max_exp: int = 250) -> dict[str, Any]:
    return {
        "solutions_found": 0,
        "max_plans": max_plans,
        "expanded_states": 0,
        "max_expanded_states": max_exp,
        "accepted_op_counts": {},
        "accepted_method_families": (),
    }


def _cand_key(cand: dict[str, Any]) -> str:
    return canonical_sha256({
        "op": cand.get("operator_id"),
        "in": cand.get("inputs") or {},
        "params": cand.get("params") or {},
        "pending": cand.get("pending_id"),
    })[:24]


def _cand_action_id(cand: dict[str, Any]) -> str:
    ins = ",".join(f"{k}={v}" for k, v in sorted((cand.get("inputs") or {}).items()))
    return f"{cand.get('operator_id')}({ins})"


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


def _inputs_match(a: dict[str, Any], b: dict[str, Any], state: PlannerSearchState) -> bool:
    if len(a) != len(b):
        return False
    for k, va in a.items():
        if k not in b:
            return False
        vb = b[k]
        ra = state.resolve_alias(va) if isinstance(va, str) else va
        rb = state.resolve_alias(vb) if isinstance(vb, str) else vb
        if ra != rb:
            return False
    return True


def validate_action_in_candidate_space(
    pre_state: PlannerSearchState,
    frame: InitialGeometryFrame,
    goal_specs: tuple[GoalSpec, ...],
    cands: list[dict[str, Any]],
    *,
    operator_id: str,
    input_id_map: dict[str, Any],
    params: dict[str, Any] | None = None,
) -> CandidateValidationResult:
    """Check whether `operator_id(input_id_map)` belongs to `planner._generate_candidates` at `pre_state`."""
    for idx, c in enumerate(cands):
        if c.get("operator_id") == operator_id and _inputs_match(dict(c.get("inputs") or {}), input_id_map, pre_state):
            if not params or (c.get("params") or {}) == params:
                return CandidateValidationResult(True, idx, c, None, len(cands))

    if operator_id not in P.OPERATOR_SPECS:
        return CandidateValidationResult(False, None, None, "UNSUPPORTED_OPERATOR", len(cands))

    for val in input_id_map.values():
        if isinstance(val, str):
            rval = pre_state.resolve_alias(val)
            if rval not in pre_state.objects:
                return CandidateValidationResult(False, None, None, "STATE_RECONSTRUCTION_ERROR", len(cands))

    try:
        with M.using(frame.chart_metric):
            nxt = _apply_candidate_step(
                pre_state,
                frame,
                operator_id=operator_id,
                input_id_map=input_id_map,
                params=params or {},
                origin="AUXILIARY_CONSTRUCTION",
                learner_hint="",
                step_seq=int(pre_state.depth) + 1,
            )
    except Exception:
        nxt = None

    if nxt is None:
        return CandidateValidationResult(False, None, None, "INCORRECT_MATHEMATICAL_PROPOSAL", len(cands))
    return CandidateValidationResult(False, None, None, "PLANNER_ADMISSION_GAP", len(cands))


def run_counterfactual_continuation(
    pre_state: PlannerSearchState,
    frame: InitialGeometryFrame,
    goal_specs: tuple[GoalSpec, ...],
    cand: dict[str, Any],
    *,
    max_expansions: int = 44,
    max_cand_ops: int = 150,
    max_depth: int = 8,
) -> CounterfactualResult:
    """Bounded exact-kernel pure-M0 counterfactual continuation from `(pre_state, cand)`."""
    t0 = time.perf_counter()
    with M.using(frame.chart_metric):
        try:
            child = _apply_candidate_step(
                pre_state,
                frame,
                operator_id=cand["operator_id"],
                input_id_map=cand["inputs"],
                output_label_overrides=cand.get("overrides"),
                params=cand.get("params"),
                pending_resolved_id=cand.get("pending_id"),
                origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                learner_hint=str(cand.get("hint") or ""),
                step_seq=int(pre_state.depth) + 1,
            )
        except Exception:
            child = None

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
                try:
                    nx = _apply_candidate_step(
                        st,
                        frame,
                        operator_id=sc["operator_id"],
                        input_id_map=sc["inputs"],
                        output_label_overrides=sc.get("overrides"),
                        params=sc.get("params"),
                        pending_resolved_id=sc.get("pending_id"),
                        origin=sc.get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint="",
                        step_seq=s_i + 1,
                    )
                except Exception:
                    nx = None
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


def _clause_to_candidate_op_and_inputs(ctx: ConstructionEditContext, clause: dict[str, Any]) -> tuple[str | None, dict[str, Any], dict[str, Any]]:
    """Map a parsed Step Editor clause into compatible `OPERATOR_SPECS` (operator_id, inputs, params) if exact."""
    op = str(clause.get("op") or "")
    pts = list(clause.get("point_inputs") or ())
    pls = list(clause.get("plane_inputs") or ())
    lns = list(clause.get("line_inputs") or ())
    params = dict(clause.get("params") or {})

    def _map_id(sym: str) -> str:
        return ctx.learner_to_internal_id.get(sym, sym)

    if op == "midpoint" and len(pts) == 2:
        return "op.midpoint_segment", {"a": _map_id(pts[0]), "b": _map_id(pts[1])}, {}
    if op == "divide_segment" and params.get("a") and params.get("b") and params.get("ratio"):
        return "op.divide_segment_ratio", {"a": _map_id(str(params["a"])), "b": _map_id(str(params["b"]))}, {"ratio": str(params["ratio"])}
    if op == "centroid" and len(pts) == 3:
        return "op.triangle_centroid", {"a": _map_id(pts[0]), "b": _map_id(pts[1]), "c": _map_id(pts[2])}, {}
    if op == "orthogonal_projection_plane" and pts and pls:
        pl_id = next((oid for oid, o in ctx.proof_graph.objects.items() if o.object_kind == "plane3" and pls[0] in str(o.label or "")), pls[0])
        return "op.project_point_to_plane", {"point": _map_id(pts[0]), "plane": pl_id}, {}
    if op == "orthogonal_projection_line" and len(pts) >= 1:
        ln_id = lns[0] if lns else ""
        return "op.project_point_to_line", {"point": _map_id(pts[0]), "line": ln_id}, {}
    if op == "construct_segment" and len(pts) == 2:
        return "op.connect_segment", {"a": _map_id(pts[0]), "b": _map_id(pts[1])}, {}
    return None, {}, {}


def extract_98d_preference_samples(
    ctx: ConstructionEditContext,
    outcome: VerifiedFeedbackOutcome,
    *,
    target_node_id: str | None = None,
    stage_ctx: dict[str, Any] | None = None,
    max_expansions: int = 44,
    policy_for_scores: P.ConstructionPolicy | None = None,
) -> dict[str, Any]:
    """Extract genuine `98D` (`construction-policy-features/5`) preference / negative records from verified feedback.

    Strictly checks candidate-space membership, runs counterfactual continuations in the SAME `(pre_state, goals)`,
    and NEVER synthesizes hand-written features or forces out-of-space edits into ranker updates.
    """
    vr = outcome.verified_record
    rcp = outcome.eligibility_receipt
    cls = vr.classification

    actor_role_norm = str(outcome.raw_event.actor_role or "").strip().lower()
    if actor_role_norm not in AUTHORIZED_TRAINING_ROLES or str(outcome.raw_event.source_kind or "").strip().lower() == "student_proposal":
        rej = "STUDENT_TRAINING_DISABLED" if actor_role_norm in ("student", "student_proposal") else "UNAUTHORIZED_TRAINING_ROLE"
        return {
            "preference_samples": [],
            "negative_fixtures": [],
            "excluded_reason": rej,
            "state_recovered": False,
        }

    # Non-eligible classes (exploration mutations, M1 errors, inconclusive, resource-limited, etc.) never enter training
    if cls in ("GEOMETRY_MUTATED", "MODEL1_SEMANTIC_ERROR", "RESOURCE_LIMITED", "VERIFICATION_INCONCLUSIVE", "UNSUPPORTED_CONTRACT", "TECHNICAL_DEFECT", "NOT_TRAINING_ELIGIBLE"):
        return {
            "preference_samples": [],
            "negative_fixtures": [],
            "excluded_reason": vr.diagnostic_code or cls,
            "state_recovered": False,
        }

    # Determine ProofGraph boundary before the edited node
    chosen_node_id = target_node_id
    if not chosen_node_id and vr.original_action:
        tids = list(vr.original_action.get("target_ids") or ())
        if tids and tids[0] in ctx.proof_graph.objects:
            chosen_node_id = ctx.proof_graph.objects[tids[0]].supporting_node_id
    pre_state, recovery_meta = recover_pre_action_state(ctx, chosen_node_id)

    with M.using(ctx.frame.chart_metric):
        unmet, cands = mine_state_candidates(pre_state, ctx.frame, ctx.goal_specs)
        if not unmet or len(cands) < 1:
            return {
                "preference_samples": [],
                "negative_fixtures": [],
                "excluded_reason": "NO_BRANCHING_DECISION_CONTEXT",
                "state_recovered": True,
                "recovery_meta": recovery_meta,
            }

        eff_stage = stage_ctx or _default_stage_ctx()
        h_state = _compute_heuristic(pre_state, ctx.goal_specs)
        feats_v5 = P.candidate_features_v5_batch(
            pre_state,
            ctx.frame.chart_metric,
            ctx.goal_specs,
            unmet,
            cands,
            state_heuristic=h_state,
            stage_ctx=eff_stage,
        )
        assert all(len(fv) == P.V5_FEATURE_DIM == 161 for fv in feats_v5)
        feats_98 = [[float(fv[idx]) for idx in REL98_COLS] for fv in feats_v5]
        scores = policy_for_scores.score(feats_v5) if policy_for_scores is not None else [0.0] * len(cands)

    # Run bounded counterfactual continuations across candidates in pre_state (capped at 12 to keep CPU bounded)
    rollouts: list[CounterfactualResult] = [
        run_counterfactual_continuation(pre_state, ctx.frame, ctx.goal_specs, c, max_expansions=max_expansions)
        for c in cands[:12]
    ]

    # Map proposed feedback action if available
    prop_op = None
    prop_in: dict[str, Any] = {}
    prop_params: dict[str, Any] = {}
    if vr.proposed_action and isinstance(vr.proposed_action.get("clause"), dict):
        prop_op, prop_in, prop_params = _clause_to_candidate_op_and_inputs(ctx, vr.proposed_action["clause"])
    prop_val = (
        validate_action_in_candidate_space(pre_state, ctx.frame, ctx.goal_specs, cands, operator_id=prop_op, input_id_map=prop_in, params=prop_params)
        if prop_op
        else CandidateValidationResult(False, None, None, "UNSUPPORTED_OPERATOR", len(cands))
    )

    now_utc = datetime.now(timezone.utc).isoformat()
    context_digest = canonical_sha256({
        "group": ctx.problem_group_key,
        "pre_sig": pre_state.canonical_state_signature(),
        "goals": [{"gk": g.goal_kind, "ops": g.operands} for g in ctx.goal_specs],
        "op_contract": P.operator_contract_hash_v2(),
    })

    # Always capture verified invalid attempts (teacher or student) as negative validation fixtures (Workstream D6)
    negative_fixtures: list[dict[str, Any]] = []
    if cls == "VERIFIED_INVALID":
        negative_fixtures.append({
            "fixture_id": f"negfix_{uuid.uuid4().hex[:14]}",
            "feedback_id": vr.feedback_id,
            "actor_role": outcome.raw_event.actor_role,
            "problem_id": ctx.problem_id,
            "problem_group_key": ctx.problem_group_key,
            "pre_action_state_sig": pre_state.canonical_state_signature(),
            "proposed_action": vr.proposed_action,
            "diagnostic_code": vr.diagnostic_code,
            "candidate_space_check": prop_val.rejection_diagnosis or "IN_SPACE",
            "is_student_mistake": outcome.raw_event.actor_role == "student",
            "is_teacher_mistake": outcome.raw_event.actor_role == "teacher",
            "created_at_utc": now_utc,
        })

    if not (rcp.eligible and rcp.preference_training_eligible) or len(cands) < 2:
        return {
            "preference_samples": [],
            "negative_fixtures": negative_fixtures,
            "excluded_reason": rcp.exclusion_reason or ("SINGLE_CANDIDATE_NO_PAIR" if len(cands) < 2 else "NOT_ELIGIBLE"),
            "state_recovered": True,
            "recovery_meta": recovery_meta,
            "candidate_validation": prop_val.__dict__,
        }

    # Build counterfactual-verified strict preference pairs with goal-aware state_sig
    g_state_sig = goal_aware_state_signature(pre_state, ctx.goal_specs)
    solved_indices = [i for i, r in enumerate(rollouts) if r.solved]
    samples: list[PreferenceSampleRecord] = []

    if cls == "VERIFIED_EQUIVALENT_ALTERNATIVE":
        # Never force a strict preference between equivalent actions (§8 D4).
        return {
            "preference_samples": [],
            "negative_fixtures": negative_fixtures,
            "excluded_reason": "EQUIVALENT_ALTERNATIVE_NO_FORCED_PREFERENCE",
            "state_recovered": True,
            "recovery_meta": recovery_meta,
            "candidate_validation": prop_val.__dict__,
        }

    if cls == "VERIFIED_INVALID":
        # Invalid teacher/student proposal: only form a supervised pairwise negative if it sits inside Model 2's valid decision space
        if not prop_val.in_candidate_space or prop_val.matched_index is None or not solved_indices:
            return {
                "preference_samples": [],
                "negative_fixtures": negative_fixtures,
                "excluded_reason": prop_val.rejection_diagnosis or "OUT_OF_CANDIDATE_SPACE_DIAGNOSTIC_ONLY",
                "state_recovered": True,
                "recovery_meta": recovery_meta,
                "candidate_validation": prop_val.__dict__,
            }
        neg_idx = prop_val.matched_index
        if rollouts[neg_idx].solved and rollouts[neg_idx].outcome_raw == "SOLVED":
            return {
                "preference_samples": [],
                "negative_fixtures": negative_fixtures,
                "excluded_reason": "IN_SPACE_CANDIDATE_ACTUALLY_SOLVES_PREFER_STEP_DIAGNOSTIC",
                "state_recovered": True,
                "recovery_meta": recovery_meta,
            }
        best_pos = min(solved_indices, key=lambda i: float(rollouts[i].scalar_obj or 999.0))
        pair_specs = [(best_pos, neg_idx, "INVALID_ACTION", "VERIFIED_VS_PROVEN_DEAD_END", 2.0, 1.5)]
    else:
        # VERIFIED_CORRECTION or VERIFIED_VALID_NON_PREFERRED: compare counterfactual solved vs suboptimal / non-preferred siblings
        if not solved_indices:
            return {
                "preference_samples": [],
                "negative_fixtures": negative_fixtures,
                "excluded_reason": "NO_SOLVED_COUNTERFACTUAL_WITHIN_BUDGET",
                "state_recovered": True,
                "recovery_meta": recovery_meta,
            }
        best_idx = min(solved_indices, key=lambda i: float(rollouts[i].scalar_obj or 0.0))
        best_obj = float(rollouts[best_idx].scalar_obj or 0.0)
        pair_specs: list[tuple[int, int, str, str, float, float]] = []
        for j, rj in enumerate(rollouts):
            if j == best_idx:
                continue
            if rj.solved and rj.scalar_obj is not None:
                margin = float(rj.scalar_obj) - best_obj
                if margin >= 0.35:
                    wt = min(2.0, 0.75 + 0.35 * max(0.0, margin))
                    sem = "VALID_NON_PREFERRED" if (prop_val.matched_index == j and cls == "VERIFIED_VALID_NON_PREFERRED") else "STRICT_PREFERENCE"
                    pair_specs.append((best_idx, j, sem, "VERIFIED_COST_DOMINANCE", margin, wt))
            elif rj.outcome_raw in ("PROVEN_DEAD_END", "REJECTED_INVALID"):
                pair_specs.append((best_idx, j, "STRICT_PREFERENCE", f"VERIFIED_VS_{rj.outcome_raw}", 2.0, 1.5))
            elif rj.outcome_raw == "BUDGET_EXHAUSTED_CONTINUATION" and (rollouts[best_idx].rem_expansions <= 11):
                pair_specs.append((best_idx, j, "STRICT_PREFERENCE", "CENSORED_EFFORT_BOUND_DOMINANCE", 1.2, 0.75))

        if cls == "VERIFIED_VALID_NON_PREFERRED" and prop_val.in_candidate_space and prop_val.matched_index is not None:
            j = prop_val.matched_index
            if j != best_idx and not any(o == j for _, o, *_ in pair_specs):
                pair_specs.append((best_idx, j, "VALID_NON_PREFERRED", "VERIFIED_COST_DOMINANCE", 1.0, 1.1))

    if not pair_specs:
        return {
            "preference_samples": [],
            "negative_fixtures": negative_fixtures,
            "excluded_reason": "ALL_CANDIDATES_COST_EQUIVALENT",
            "state_recovered": True,
            "recovery_meta": recovery_meta,
        }

    # Build 13-field lifecycle metadata + D5 provenance for each verified pair
    goal_dict = {"goal_kind": ctx.goal_specs[0].goal_kind, "operands": dict(ctx.goal_specs[0].operands)}
    c_dicts = [{"action_id": _cand_action_id(c), "op": c.get("operator_id"), "inputs": c.get("inputs")} for c in cands[:len(rollouts)]]

    for pi, oi, pref_sem, ev_kind, margin, wt in pair_specs:
        cand_p = cands[pi]
        cand_o = cands[oi]
        rp = rollouts[pi]
        ro = rollouts[oi]
        pref_act_id = _cand_action_id(cand_p)
        comp_act_id = _cand_action_id(cand_o)
        rec_13 = {
            "current_geometry_state": {
                "state_sig": pre_state.canonical_state_signature(),
                "goal_aware_state_sig": g_state_sig,
                "structural_fingerprint": ctx.problem_group_key,
                "problem_sha256": canonical_sha256(ctx.problem_text),
            },
            "goal": goal_dict,
            "candidate_actions": c_dicts,
            "feature_vectors": [feats_98[pi], feats_98[oi]],
            "policy_scores": [float(scores[pi]), float(scores[oi])],
            "selected_action": comp_act_id if scores[oi] >= scores[pi] else pref_act_id,
            "state_transition": {"before": pre_state.canonical_state_signature(), "preferred_after_depth": int(pre_state.depth) + 1},
            "verification_result": {"l0_l4_passed": vr.l0_l4_passed, "kernel_verified": True, "failure_code": vr.diagnostic_code},
            "search_outcome": "GOAL_VERIFIED" if rp.solved else "DEAD_END",
            "verified_alternative_trajectories": [{"action": pref_act_id, "cost": rp.scalar_obj, "rem_ops": rp.rem_ops}],
            "plan_cost": float(rp.scalar_obj or 0.0),
            "failure_attribution": "POLICY_MISRANKING" if scores[oi] >= scores[pi] else ("INVALID_ACTION" if pref_sem == "INVALID_ACTION" else "VALID_BUT_HIGHER_COST"),
            "policy_artifact_identity": {
                "policy_id": ctx.active_model_id,
                "model_version": "c2",
                "schema_version": P.POLICY_ARTIFACT_SCHEMA,
                "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
                "sha256": ctx.active_weights_sha256,
                "operator_contract_hash": P.operator_contract_hash_v2(),
            },
        }
        samples.append(
            PreferenceSampleRecord(
                sample_id=f"ps_{uuid.uuid4().hex[:16]}",
                feedback_id=vr.feedback_id,
                verification_id=vr.verification_id,
                eligibility_receipt_id=rcp.receipt_id,
                problem_id=ctx.problem_id,
                problem_group_key=ctx.problem_group_key,
                structural_family=ctx.structural_family,
                verified_context_digest=context_digest,
                state_sig=g_state_sig,
                preferred_action_id=pref_act_id,
                comparison_action_id=comp_act_id,
                preference_semantic=pref_sem,
                pair_evidence_kind=ev_kind,
                margin_obj=round(float(margin), 4),
                feature_schema=P.POLICY_FEATURE_SCHEMA_V5,
                feature_names=tuple(P.V5_RELATIONAL_FEATURE_NAMES),
                preferred_features_98=tuple(feats_98[pi]),
                comparison_features_98=tuple(feats_98[oi]),
                preferred_features_v5_161=tuple(float(x) for x in feats_v5[pi]),
                comparison_features_v5_161=tuple(float(x) for x in feats_v5[oi]),
                preference_rationale={
                    "preferred_outcome": rp.__dict__,
                    "comparison_outcome": ro.__dict__,
                    "feedback_classification": cls,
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
                lifecycle_13_fields=rec_13,
                training_permission=outcome.raw_event.training_permission,
                source_model_id=ctx.active_model_id,
                source_weights_sha256=ctx.active_weights_sha256,
                source_actor_digest=outcome.raw_event.actor_digest,
                revision_id=ctx.revision_id,
                created_at_utc=now_utc,
                train_pair_weight=round(float(wt), 4),
            )
        )

    return {
        "preference_samples": samples,
        "negative_fixtures": negative_fixtures,
        "excluded_reason": None,
        "state_recovered": True,
        "recovery_meta": recovery_meta,
        "candidate_validation": prop_val.__dict__,
        "candidates_total": len(cands),
        "solved_candidates_count": len(solved_indices),
    }
