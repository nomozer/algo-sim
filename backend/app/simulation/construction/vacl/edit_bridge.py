# -*- coding: utf-8 -*-
"""Authoritative B7b Construction Edit Context, Execution & C2 Auto-Verification Bridge."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any
import uuid

from app.ai.step_edit_route import DEFAULT_SCENE3D_HOOKS
from app.simulation.geometry import exact as E
from app.simulation.geometry_functions import step_editor as SE
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

from ..graph import ConstructionProofGraph, PresentationStepGraph, graph_sha256, learner_display_names
from ..operators import GoalSpec
from ..presentation_adapter import (
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
)
from ..state import InitialGeometryFrame
from ..verifier import verify_full_proof_and_scene
from .schema import (
    AUTHORIZED_TRAINING_ROLES,
    FORBIDDEN_CLIENT_ASSERTION_FIELDS,
    PROPOSAL_CONTRACT_VERSION,
    LearningEligibilityReceipt,
    RawFeedbackEvent,
    StudentProposalEnvelope,
    TrustedActorContext,
    VerifiedCorrectionRecord,
    canonical_sha256,
    contains_pii,
    normalize_vi_text_key,
    sign_server_receipt,
    source_actor_digest,
    verify_trusted_actor_context,
)

_UNSUPPORTED_REFUSAL_CODES = frozenset({
    "UNSUPPORTED_REGISTRY_OPERATION",
    "UNSUPPORTED_STEP_SYNTAX",
    "UNSUPPORTED_DOWNSTREAM_RECOMPUTE",
    "UNSUPPORTED_CURVED_OR_FREEFORM_STEP",
})

_NON_EDITABLE_REFUSAL_CODES = frozenset({
    "INITIAL_STEP_NOT_EDITABLE",
    "READOUT_STEP_NOT_EDITABLE",
    "PRESENTATION_SCAFFOLD_NOT_EDITABLE",
})

_ALLOWED_DIRECT_EDIT_ROLES = AUTHORIZED_TRAINING_ROLES
_PRIVILEGE_ESCALATION_KEYS = frozenset({"actor_role", "role", "is_admin", "is_teacher", "bypass_verification", "skip_verification"})


@dataclass(frozen=True)
class StepEditabilityInfo:
    """Server-authoritative inspection of a B7b formation step."""

    step_id: str
    step_index: int
    editable: bool
    reason_code: str
    target_ids: tuple[str, ...]
    object_types: tuple[str, ...]
    proof_node_ids: tuple[str, ...]
    producing_operations: tuple[str, ...]
    is_pending_premise: bool
    display_labels: dict[str, str]
    learner_text: str


@dataclass(frozen=True)
class ConstructionEditContext:
    """Authoritative server context linking B7b ProofGraph/Frame/Goals with Step Editor Scene3D."""

    problem_id: str
    revision_id: str
    problem_text: str
    problem_group_key: str
    structural_family: str
    frame: InitialGeometryFrame
    goal_specs: tuple[GoalSpec, ...]
    original_answers_exact: dict[str, str]
    proof_graph: ConstructionProofGraph
    presentation_graph: PresentationStepGraph
    scene3d: dict[str, Any]
    active_model_id: str
    active_weights_sha256: str
    effective_search_config: dict[str, Any]
    learner_to_internal_id: dict[str, str]
    internal_to_learner_id: dict[str, str]
    pending_premise_map: dict[str, dict[str, Any]]
    model1_verified: bool = True
    model1_diagnostic_code: str | None = None
    source_meta: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class VerifiedFeedbackOutcome:
    """Structured result combining raw event, exact edit output, server verification & auto-eligibility."""

    raw_event: RawFeedbackEvent
    verified_record: VerifiedCorrectionRecord
    eligibility_receipt: LearningEligibilityReceipt
    edit_result: dict[str, Any] | None
    rebuilt_scene3d: dict[str, Any] | None
    student_safe_bundle: dict[str, Any] | None
    student_proposal: StudentProposalEnvelope | None
    model1_handoffDiagnostic: dict[str, Any] | None


def _compute_frame_group_key(frame: InitialGeometryFrame, goal_specs: tuple[GoalSpec, ...]) -> str:
    """One key for a figure and its question, whatever the points are called, the unit, or the size of the figure."""
    points, pending = frame.points, frame.pending_constructions
    marks: dict[Any, list[list[str]]] = {label: [] for label in (*points, *(c.output_label for c in pending))}
    rest: list[list[str]] = []

    def mark(value: Any, where: list[str]) -> None:
        """Note on each point what the question and the constructions of the problem use it for."""
        if isinstance(value, dict):
            for key, item in value.items():
                mark(item, [*where, str(key)])
        elif isinstance(value, (list, tuple)):
            for item in value:
                mark(item, where)
        else:
            names = re.findall(r"[A-Za-z]\d*'*", value) if isinstance(value, str) and value not in marks else [value]
            if names and all(name in marks for name in names):
                for name in names:
                    marks[name].append(where)
            else:
                rest.append([*where, str(value)])

    for goal in goal_specs:
        mark(goal.operands, [goal.goal_kind])
    for made in reversed(pending):
        mark([made.input_refs, made.params], [made.operator_id, canonical_sha256(sorted(marks[made.output_label]))])
    span = {(p, q): frame.chart_metric.dot(b - a, b - a) for p, a in points.items() for q, b in points.items()}
    largest = max(span.values(), default=0) or 1
    role = {p: canonical_sha256(sorted(marks[p])) for p in points}
    for _ in range(2):  # a point is known by its own use and by its distances to the others and their use
        role = {p: canonical_sha256([role[p], sorted([str(span[p, q] / largest), role[q]] for q in points)]) for p in points}
    return f"vacl_grp:{canonical_sha256([sorted(role.values()), sorted(rest)])[:20]}"


def build_edit_context_from_plan_result(
    *,
    problem_id: str,
    problem_text: str,
    structural_family: str,
    frame: InitialGeometryFrame,
    goal_specs: tuple[GoalSpec, ...],
    plan_result: Any,
    revision_id: str = "rev-1",
    active_model_id: str = "axo-amocl-unified_v5_rel98_linear@c2",
    active_weights_sha256: str = "",
    effective_search_config: dict[str, Any] | None = None,
    model1_verified: bool = True,
    model1_diagnostic_code: str | None = None,
) -> ConstructionEditContext:
    """Construct an authoritative server-side `ConstructionEditContext` from a verified B7b plan."""
    if getattr(plan_result, "status", None) != "GOAL_VERIFIED" or getattr(plan_result, "best_plan", None) is None:
        raise ValueError(f"Cannot build edit context for unsolved plan (status={getattr(plan_result, 'status', None)!r})")
    best = plan_result.best_plan
    pg: ConstructionProofGraph = best.proof_graph
    psg: PresentationStepGraph = best.presentation_graph
    scene3d = compile_proof_graph_to_scene3d(frame, pg, psg)
    rep = verify_full_proof_and_scene(pg, frame.chart_metric, scene3d=scene3d, strict_node_replay=True)
    if not rep.passed:
        raise ValueError(f"Initial proof/scene failed L0-L4 verification: {rep.failure_code}: {rep.failure_detail}")

    internal_to_learner = learner_display_names(
        pg,
        reserved_points=tuple(frame.points),
        problem_text=str(problem_text or getattr(frame, "problem_text", "") or ""),
    )
    learner_to_internal: dict[str, str] = {}
    for iid, lbl in sorted(internal_to_learner.items()):
        learner_to_internal.setdefault(lbl, iid)
    for o in scene3d.get("objects") or ():
        if o.get("type") == "point3" and o.get("id"):
            nt = str(o.get("notation") or o.get("display_label") or "").strip()
            if nt and nt not in learner_to_internal:
                learner_to_internal[nt] = str(o["id"])

    pending_map: dict[str, dict[str, Any]] = {}
    for pc in frame.pending_constructions:
        pending_map[pc.output_label] = {
            "req_id": pc.req_id,
            "operator_id": pc.operator_id,
            "output_label": pc.output_label,
            "input_refs": dict(pc.input_refs),
            "params": dict(pc.params),
        }

    orig_answers = {
        str(k): str(v.get("text") or v.get("coef") or v) if isinstance(v, dict) else str(v)
        for k, v in (getattr(best, "answers_exact", None) or {}).items()
    }
    return ConstructionEditContext(
        problem_id=str(problem_id),
        revision_id=str(revision_id),
        problem_text=str(problem_text),
        problem_group_key=_compute_frame_group_key(frame, goal_specs),
        structural_family=str(structural_family or "polyhedral"),
        frame=frame,
        goal_specs=tuple(goal_specs),
        original_answers_exact=orig_answers,
        proof_graph=pg,
        presentation_graph=psg,
        scene3d=scene3d,
        active_model_id=str(active_model_id),
        active_weights_sha256=str(active_weights_sha256),
        effective_search_config=dict(effective_search_config or {}),
        learner_to_internal_id=learner_to_internal,
        internal_to_learner_id=internal_to_learner,
        pending_premise_map=pending_map,
        model1_verified=bool(model1_verified),
        model1_diagnostic_code=model1_diagnostic_code,
    )


def inspect_step_editability(ctx: ConstructionEditContext, step_id: str) -> StepEditabilityInfo:
    """Inspect a B7b formation step and report exact editability & backing proof nodes."""
    steps = (ctx.scene3d.get("formation") or {}).get("steps") or []
    step = next((s for s in steps if str(s.get("step_id") or "") == step_id), None)
    if step is None:
        return StepEditabilityInfo(
            step_id=step_id,
            step_index=-1,
            editable=False,
            reason_code="STEP_TARGET_NOT_FOUND",
            target_ids=(),
            object_types=(),
            proof_node_ids=(),
            producing_operations=(),
            is_pending_premise=False,
            display_labels={},
            learner_text="",
        )

    by_id = {o["id"]: o for o in (ctx.scene3d.get("objects") or ()) if o.get("id")}
    raw_tids = [str(x) for x in (step.get("created_ids") or step.get("focus_ids") or ()) if str(x) in by_id]
    sidx = int(step.get("step_index", 0))
    ltext = str(step.get("learner_text") or "")

    objs = [by_id[t] for t in raw_tids]
    otypes = tuple(str(o.get("type") or "") for o in objs)
    pnodes = tuple(
        str((o.get("source") or {}).get("proof_node_id") or "")
        for o in objs
        if (o.get("source") or {}).get("proof_node_id")
    )
    prod_ops = tuple(
        str(o.get("producer") or (o.get("source") or {}).get("producing_operation_id") or "")
        for o in objs
        if (o.get("producer") or (o.get("source") or {}).get("producing_operation_id"))
    )
    dlabels = {t: str(by_id[t].get("display_label") or by_id[t].get("notation") or t) for t in raw_tids}
    is_pending = any(t in ctx.pending_premise_map for t in raw_tids)

    f_roles = {str(r) for r in (step.get("formation_roles") or ())}
    p_role = str(step.get("presentation_role") or "")
    if (
        step_id in ("step_0", "pstep_0")
        or bool(f_roles & {"CONSTRUCT_BASE", "CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY", "CONSTRUCT_TRANSLATED_FACE", "CLOSE_SOLID"})
        or (objs and all(o.get("origin") == "given" for o in objs))
    ):
        return StepEditabilityInfo(
            step_id=step_id,
            step_index=sidx,
            editable=False,
            reason_code="INITIAL_STEP_NOT_EDITABLE",
            target_ids=tuple(raw_tids),
            object_types=otypes,
            proof_node_ids=pnodes,
            producing_operations=prod_ops,
            is_pending_premise=True,
            display_labels=dlabels,
            learner_text=ltext,
        )

    has_geom_created = any(
        o.get("type") in ("point3", "segment3", "line3", "plane3", "section", "sphere3", "circle3")
        for o in objs
    )
    if (
        step.get("semantic_kind") == "FINAL_RESULT"
        or p_role in ("OBSERVATION", "CLOSE_SECTION")
        or (objs and all(o.get("type") == "quantity" for o in objs))
        or (bool(step.get("readout_ids")) and not has_geom_created)
    ):
        return StepEditabilityInfo(
            step_id=step_id,
            step_index=sidx,
            editable=False,
            reason_code="READOUT_STEP_NOT_EDITABLE",
            target_ids=tuple(raw_tids),
            object_types=otypes,
            proof_node_ids=pnodes,
            producing_operations=prod_ops,
            is_pending_premise=False,
            display_labels=dlabels,
            learner_text=ltext,
        )

    non_qty = [t for t in raw_tids if by_id[t].get("type") != "quantity"]
    if not non_qty:
        return StepEditabilityInfo(
            step_id=step_id,
            step_index=sidx,
            editable=False,
            reason_code="STEP_TARGET_NOT_FOUND",
            target_ids=(),
            object_types=otypes,
            proof_node_ids=pnodes,
            producing_operations=prod_ops,
            is_pending_premise=is_pending,
            display_labels=dlabels,
            learner_text=ltext,
        )

    if all(
        t not in ctx.proof_graph.objects
        and (
            (by_id[t].get("source") or {}).get("provenance") == "PRESENTATION_PERP_WITNESS"
            or by_id[t].get("producer") in ("perp_face_altitude_witness", "sphere_foundation_great_circle")
        )
        for t in non_qty
    ):
        return StepEditabilityInfo(
            step_id=step_id,
            step_index=sidx,
            editable=False,
            reason_code="PRESENTATION_SCAFFOLD_NOT_EDITABLE",
            target_ids=tuple(non_qty),
            object_types=otypes,
            proof_node_ids=pnodes,
            producing_operations=prod_ops,
            is_pending_premise=is_pending,
            display_labels=dlabels,
            learner_text=ltext,
        )

    editable_targets = [t for t in non_qty if by_id[t].get("origin") != "given"] or non_qty
    editable_objs = [by_id[t] for t in editable_targets]
    editable_pnodes = tuple(
        str((o.get("source") or {}).get("proof_node_id") or "")
        for o in editable_objs
        if (o.get("source") or {}).get("proof_node_id")
    ) or pnodes
    editable_ops = tuple(
        str(o.get("producer") or (o.get("source") or {}).get("producing_operation_id") or "")
        for o in editable_objs
        if (o.get("producer") or (o.get("source") or {}).get("producing_operation_id"))
    ) or prod_ops

    return StepEditabilityInfo(
        step_id=step_id,
        step_index=sidx,
        editable=True,
        reason_code="EDITABLE",
        target_ids=tuple(editable_targets),
        object_types=tuple(str(o.get("type") or "") for o in editable_objs),
        proof_node_ids=editable_pnodes,
        producing_operations=editable_ops,
        is_pending_premise=is_pending,
        display_labels=dlabels,
        learner_text=ltext,
    )


def _check_source_premises_and_goal_preserved(
    ctx: ConstructionEditContext,
    before_scene: dict[str, Any],
    after_scene: dict[str, Any],
    *,
    primary_target_id: str,
) -> tuple[bool, bool, str]:
    """Check (1) source premise preservation (incl. pending premise coordinates) and (2) target goal preservation."""
    before_objs = {o["id"]: o for o in (before_scene.get("objects") or ()) if o.get("id")}
    after_objs = {o["id"]: o for o in (after_scene.get("objects") or ()) if o.get("id")}

    # 1a. All GIVEN objects in frame must retain exact geometry
    premises_ok = True
    premise_note = "all_given_and_pending_premises_preserved"
    for oid, bo in before_objs.items():
        if bo.get("origin") == "given":
            ao = after_objs.get(oid)
            if ao is None:
                premises_ok = False
                premise_note = f"given_object_missing:{oid}"
                break
            for coord_k in ("xyz", "point", "direction", "normal", "point_a", "point_b"):
                if bo.get(coord_k) != ao.get(coord_k):
                    premises_ok = False
                    premise_note = f"given_object_mutated:{oid}"
                    break
            if not premises_ok:
                break

    # 1b. Pending constructions (source-text points/planes defined in problem premises, e.g. M=mid(SA), TI/TM=1/4)
    if premises_ok:
        for pid in ctx.pending_premise_map:
            bo = before_objs.get(pid)
            ao = after_objs.get(pid)
            if bo is None or ao is None:
                premises_ok = False
                premise_note = f"pending_premise_missing:{pid}"
                break
            # Compare exact coordinates / plane normal for EVERY pending premise, not only primary_target_id
            if any(bo.get(k) != ao.get(k) for k in ("xyz", "point", "normal", "direction")):
                premises_ok = False
                premise_note = f"pending_premise_mutated:{pid}"
                break

    # 2. Target goal values in after_scene vs ctx.original_answers_exact
    goal_ok = True
    b_kqs = {o["id"]: o for o in before_objs.values() if o.get("type") == "quantity" and str(o.get("producer") or "").startswith("goal.")}
    a_kqs = {o["id"]: o for o in after_objs.values() if o.get("type") == "quantity" and str(o.get("producer") or "").startswith("goal.")}
    for qid, bo in b_kqs.items():
        ao = a_kqs.get(qid)
        if ao is None:
            goal_ok = False
            break
        if bo.get("value") is not None and ao.get("value") != bo.get("value"):
            goal_ok = False
            break
    if goal_ok and ctx.original_answers_exact and len(a_kqs) == 1 and len(ctx.original_answers_exact) == 1:
        sole_ao = next(iter(a_kqs.values()))
        sole_expected = next(iter(ctx.original_answers_exact.values()))
        if sole_ao.get("value") is not None and str(sole_ao.get("value")) != str(sole_expected):
            goal_ok = False

    return premises_ok, goal_ok, premise_note


def _classify_refusal(code: str, detail: str, *, student_proposal: StudentProposalEnvelope | None) -> tuple[str, str]:
    """Map deterministic step_editor refusal to (classification, failure_attribution)."""
    if code in _UNSUPPORTED_REFUSAL_CODES:
        return "UNSUPPORTED_CONTRACT", "REGISTRY_CONTRACT"
    if code in _NON_EDITABLE_REFUSAL_CODES:
        return "NOT_TRAINING_ELIGIBLE", "PRESENTATION"
    if code in (
        "MISSING_DEPENDENCY",
        "MISSING_REFERENCE",
        "CYCLE_DEPENDENCY",
        "ROLE_ASSERTION_FAILED",
        "STEP_TYPE_MISMATCH",
        "SYMBOL_CONFLICT",
        "DUPLICATE_OBJECT_IDENTIFIER",
        "PLANE_VERTEX_INCIDENCE_MISMATCH",
        "SECTION_BOUNDARY_MISMATCH",
        "DOWNSTREAM_CIRCUMSCRIBED_SPHERE_BROKEN",
        "DOWNSTREAM_PERPENDICULAR_INVARIANT_BROKEN",
        "DOWNSTREAM_ORTHOGONALITY_BROKEN",
        "GEOMETRIC_STEP_CONTRADICTION",
        "MIDPOINT_VERIFICATION_FAILED",
        "RATIO_VERIFICATION_FAILED",
        "PROJECTION_VERIFICATION_FAILED",
        "INTERSECTION_VERIFICATION_FAILED",
        "BISECTOR_VERIFICATION_FAILED",
        "CONTINUITY_VALIDATION_FAILED",
        "COLLINEAR_POINTS",
        "NON_COPLANAR_POINTS",
        "DEGENERATE_PLANE",
        "DEGENERATE_LINE",
        "DEGENERATE_SEGMENT",
        "DEGENERATE_POLYGON",
        "GIVEN_POINT_MUTATION",
    ):
        return "VERIFIED_INVALID", "KERNEL_VERIFIER"
    return "VERIFICATION_INCONCLUSIVE", "KERNEL_VERIFIER"


def _adds_construction(edit_res: dict[str, Any], after_scene: dict[str, Any]) -> bool:
    """Did the teacher put a point, a plane or a segment into the step that it did not have?"""
    created = set((edit_res.get("dependency_summary") or {}).get("created_ids") or ())
    return any(o.get("id") in created and o.get("type") in ("point3", "plane3", "segment3") and o.get("notation")
               for o in after_scene.get("objects") or ())


def _is_phrasing_only_edit(
    before_scene: dict[str, Any],
    after_scene: dict[str, Any],
    edit_res: dict[str, Any],
    *,
    diff_changed: bool,
    prev_instr: str = "",
    edited_instruction: str = "",
) -> bool:
    """True when rebuild preserves exact geometry and keeps identical target types and geometric dependency inputs (wording-only)."""
    if diff_changed or _adds_construction(edit_res, after_scene):
        return False
    if edit_res.get("mode") == "NO_OP_EQUIVALENT":
        return True
    if prev_instr and edited_instruction and normalize_vi_text_key(prev_instr) == normalize_vi_text_key(edited_instruction):
        return True
    dep_sum = edit_res.get("dependency_summary") or {}
    edited_tids = list(dep_sum.get("edited_target_ids") or ())
    if not edited_tids:
        return False
    before_objs = {o["id"]: o for o in (before_scene.get("objects") or ()) if o.get("id")}
    after_objs = {o["id"]: o for o in (after_scene.get("objects") or ()) if o.get("id")}

    def _dep_geom_sig(oid: str, table: dict[str, dict[str, Any]]) -> tuple[Any, ...] | None:
        o = table.get(oid)
        if o is None:
            return None
        ot = o.get("type")
        if ot == "point3" and o.get("xyz"):
            return ("point3", tuple(o["xyz"]))
        if ot in ("line3", "plane3"):
            hv = SE._hydrate_object_value(o, {})
            return (ot, hv)
        return (ot, oid)

    for tid in edited_tids:
        bo = before_objs.get(tid)
        ao = after_objs.get(tid)
        if bo is None or ao is None or bo.get("type") != ao.get("type"):
            return False
        b_deps = list(bo.get("depends") or ())
        a_deps = list(ao.get("depends") or ())
        if set(b_deps) == set(a_deps):
            continue
        if len(b_deps) != len(a_deps):
            return False
        b_sigs = [_dep_geom_sig(d, before_objs) for d in b_deps]
        a_sigs = [_dep_geom_sig(d, after_objs) for d in a_deps]
        if any(s is None for s in (*b_sigs, *a_sigs)):
            return False
        used_a: set[int] = set()
        for bs in b_sigs:
            match_i = next(
                (
                    idx for idx, asig in enumerate(a_sigs)
                    if idx not in used_a and bs[0] == asig[0]
                    and (bs[1] == asig[1] if bs[0] not in ("line3", "plane3") else (bs[1] is not None and asig[1] is not None and SE._exact_values_equivalent(bs[1], asig[1])))
                ),
                None,
            )
            if match_i is None:
                return False
            used_a.add(match_i)
    return True


def apply_verified_b7b_step_edit(
    ctx: ConstructionEditContext,
    *,
    step_id: str,
    edited_instruction: str,
    actor_role: str,
    actor_id: str,
    revision_id: str,
    training_permission: bool,
    source_kind: str = "isolated_vacl_edit",
    client_payload: dict[str, Any] | None = None,
    student_proposal_mode: bool = False,
    protected_evaluation_match: str | None = None,
    simulate_resource_limit: bool = False,
    simulate_inconclusive: bool = False,
    auth_context: TrustedActorContext | dict[str, Any] | None = None,
    require_auth_context: bool = False,
) -> VerifiedFeedbackOutcome:
    """Execute and independently verify a B7b step edit, automatically computing server eligibility without admin approval."""
    now_utc = datetime.now(timezone.utc).isoformat()
    fb_id = f"fb_{uuid.uuid4().hex[:16]}"
    ver_id = f"ver_{uuid.uuid4().hex[:16]}"
    rcp_id = f"rcp_{uuid.uuid4().hex[:16]}"
    actor_dig = source_actor_digest(actor_role, actor_id)

    info = inspect_step_editability(ctx, step_id)
    prev_instr = info.learner_text or step_id
    norm_sub_hash = canonical_sha256({
        "group": ctx.problem_group_key,
        "step_id": step_id,
        "edited": normalize_vi_text_key(edited_instruction),
        "role": actor_role.strip().lower(),
    })

    # Detect forged client-side privilege/verification fields (§7 C4, §9 E3)
    rejected_client_fields: list[str] = []
    role_forgery_claimed = False
    if isinstance(client_payload, dict):
        for fk in FORBIDDEN_CLIENT_ASSERTION_FIELDS:
            if fk in client_payload:
                rejected_client_fields.append(fk)
        for pk in _PRIVILEGE_ESCALATION_KEYS:
            if pk in client_payload and client_payload[pk] not in (None, "", False):
                role_forgery_claimed = True
                rejected_client_fields.append(pk)

    # Check PII in payload or instruction (§9 E4)
    has_pii, pii_reasons = contains_pii({"instruction": edited_instruction, "payload": client_payload or {}})
    role_low = actor_role.strip().lower()
    effective_perm = bool(training_permission) and (not has_pii) and (role_low in _ALLOWED_DIRECT_EDIT_ROLES) and (not role_forgery_claimed)

    # Runtime student training / proposal ingestion strictly disabled (Teacher/Admin-only policy).
    proposal_env: StudentProposalEnvelope | None = None

    raw_event = RawFeedbackEvent(
        feedback_id=fb_id,
        problem_id=ctx.problem_id,
        revision_id=revision_id,
        problem_group_key=ctx.problem_group_key,
        actor_role=actor_role.strip().lower(),
        actor_digest=actor_dig,
        source_kind=source_kind,
        step_id=step_id,
        previous_instruction=prev_instr,
        proposed_instruction=edited_instruction,
        training_permission=effective_perm,
        normalized_submission_sha256=norm_sub_hash,
        client_assertions_rejected=tuple(sorted(rejected_client_fields)),
        created_at_utc=now_utc,
    )

    pg_sha = graph_sha256(ctx.proof_graph)
    pre_sig = None
    primary_node_id = info.proof_node_ids[0] if info.proof_node_ids else None
    pre_scene_sha = canonical_sha256(ctx.scene3d.get("objects") or [])

    def _finalize(
        *,
        classification: str,
        attribution: str,
        premises_ok: bool,
        goal_ok: bool,
        op_ok: bool,
        l0_l4_ok: bool,
        deps_ok: bool,
        downstream_ok: bool,
        method_equiv: bool,
        student_safe: bool,
        diag_code: str | None,
        diag_detail: str,
        eligible: bool,
        elig_status: str,
        elig_reasons: tuple[str, ...],
        excl_reason: str | None,
        edit_result: dict[str, Any] | None = None,
        rebuilt_scene3d: dict[str, Any] | None = None,
        student_bundle: dict[str, Any] | None = None,
        m1_diag: dict[str, Any] | None = None,
        proposed_act: dict[str, Any] | None = None,
        diagnostic_storage_eligible: bool = True,
        negative_validation_eligible: bool = False,
        preference_training_eligible: bool | None = None,
    ) -> VerifiedFeedbackOutcome:
        ver_rec_no_sig = VerifiedCorrectionRecord(
            verification_id=ver_id,
            feedback_id=fb_id,
            problem_id=ctx.problem_id,
            problem_group_key=ctx.problem_group_key,
            revision_id=revision_id,
            classification=classification,
            failure_attribution=attribution,
            source_premises_preserved=premises_ok,
            original_goal_preserved=goal_ok,
            operator_applicable=op_ok,
            l0_l4_passed=l0_l4_ok,
            dependencies_valid=deps_ok,
            downstream_verified=downstream_ok,
            method_equivalent=method_equiv,
            student_safe=student_safe,
            proof_graph_sha256=pg_sha,
            scene3d_sha256=pre_scene_sha if rebuilt_scene3d is None else canonical_sha256(rebuilt_scene3d.get("objects") or []),
            pre_action_state_sig=pre_sig,
            original_action={"step_id": step_id, "target_ids": list(info.target_ids), "operations": list(info.producing_operations)},
            proposed_action=proposed_act,
            diagnostic_code=diag_code,
            diagnostic_detail=diag_detail,
            active_model_id=ctx.active_model_id,
            active_weights_sha256=ctx.active_weights_sha256,
            server_receipt_sig="",
            verified_at_utc=now_utc,
        )
        ver_sig = sign_server_receipt(ver_rec_no_sig.signing_payload())
        ver_rec = VerifiedCorrectionRecord(**{**ver_rec_no_sig.to_dict(), "server_receipt_sig": ver_sig})

        pref_elig = eligible if preference_training_eligible is None else preference_training_eligible
        rcp_no_sig = LearningEligibilityReceipt(
            receipt_id=rcp_id,
            feedback_id=fb_id,
            verification_id=ver_id,
            classification=classification,
            eligible=eligible,
            eligibility_status=elig_status,
            eligibility_reasons=elig_reasons,
            exclusion_reason=excl_reason,
            duplicate_of_feedback_id=None,
            quarantine_reason=None,
            manual_admin_approval_required=False,
            decided_by="vacl_server_auto_gate",
            server_receipt_sig="",
            decided_at_utc=now_utc,
            diagnostic_storage_eligible=diagnostic_storage_eligible,
            negative_validation_eligible=negative_validation_eligible,
            preference_training_eligible=pref_elig,
        )
        rcp_sig = sign_server_receipt(rcp_no_sig.signing_payload())
        rcp = LearningEligibilityReceipt(**{**rcp_no_sig.to_dict(), "server_receipt_sig": rcp_sig})
        return VerifiedFeedbackOutcome(
            raw_event=raw_event,
            verified_record=ver_rec,
            eligibility_receipt=rcp,
            edit_result=edit_result,
            rebuilt_scene3d=rebuilt_scene3d,
            student_safe_bundle=student_bundle,
            student_proposal=proposal_env,
            model1_handoffDiagnostic=m1_diag,
        )

    # Gate 0a: Reject forged verification/eligibility/feature/role assertions from client
    if role_forgery_claimed:
        return _finalize(
            classification="NOT_TRAINING_ELIGIBLE",
            attribution="PRESENTATION",
            premises_ok=True, goal_ok=True, op_ok=False, l0_l4_ok=False,
            deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code="FORGED_ROLE_CLAIM",
            diag_detail=f"Client payload attempted forbidden privilege claim: {rejected_client_fields}",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=("client_forged_role_claim_rejected",),
            excl_reason="FORGED_ROLE_CLAIM",
        )
    if rejected_client_fields:
        return _finalize(
            classification="TECHNICAL_DEFECT",
            attribution="PRESENTATION",
            premises_ok=False, goal_ok=False, op_ok=False, l0_l4_ok=False,
            deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code="FORGED_VERIFICATION_RECEIPT",
            diag_detail=f"Client supplied forbidden server-authority fields: {rejected_client_fields}",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=("client_forged_authority_fields_rejected",),
            excl_reason="FORGED_VERIFICATION_RECEIPT",
        )

    # Gate 0b: Protected evaluation records NEVER eligible for training
    if protected_evaluation_match:
        return _finalize(
            classification="NOT_TRAINING_ELIGIBLE",
            attribution="PRESENTATION",
            premises_ok=True, goal_ok=True, op_ok=False, l0_l4_ok=False,
            deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code="PROTECTED_EVALUATION_EXCLUDED",
            diag_detail=f"Problem matches protected evaluation exclusion filter: {protected_evaluation_match}",
            eligible=False, elig_status="EXCLUDED_PROTECTED",
            elig_reasons=("protected_evaluation_corpus_excluded",),
            excl_reason=f"PROTECTED_EVALUATION_EXCLUDED:{protected_evaluation_match}",
        )

    # Gate 0c: Hard Teacher/Admin-only RBAC (student training & student proposals completely disabled)
    if role_low == "student" or role_low == "student_proposal" or source_kind.strip().lower() == "student_proposal":
        return _finalize(
            classification="NOT_TRAINING_ELIGIBLE",
            attribution="PRESENTATION",
            premises_ok=True, goal_ok=True, op_ok=False, l0_l4_ok=False,
            deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code="STUDENT_TRAINING_DISABLED",
            diag_detail=f"Student training & feedback ingestion disabled under Teacher/Admin-only policy (student_proposal_mode={student_proposal_mode}).",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=("student_training_disabled_teacher_admin_only",),
            excl_reason="STUDENT_TRAINING_DISABLED",
        )
    if role_low not in _ALLOWED_DIRECT_EDIT_ROLES:
        return _finalize(
            classification="NOT_TRAINING_ELIGIBLE",
            attribution="PRESENTATION",
            premises_ok=True, goal_ok=True, op_ok=False, l0_l4_ok=False,
            deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code="UNAUTHORIZED_ROLE",
            diag_detail=f"Role {actor_role!r} is not authorized; only Teacher/Admin accounts may submit training feedback.",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=("unauthorized_role_rejected",),
            excl_reason="UNAUTHORIZED_ROLE",
        )
    if auth_context is not None or require_auth_context:
        auth_ok, auth_err = verify_trusted_actor_context(auth_context, expected_role=role_low, expected_actor_id=actor_id)
        if not auth_ok:
            return _finalize(
                classification="NOT_TRAINING_ELIGIBLE",
                attribution="PRESENTATION",
                premises_ok=True, goal_ok=True, op_ok=False, l0_l4_ok=False,
                deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
                diag_code=auth_err,
                diag_detail=f"Trusted actor credential verification failed: {auth_err}",
                eligible=False, elig_status="INELIGIBLE",
                elig_reasons=(f"auth_context_rejected:{auth_err}",),
                excl_reason=auth_err,
            )

    # Gate 0d: Stale revision check
    if str(revision_id) != ctx.revision_id:
        return _finalize(
            classification="NOT_TRAINING_ELIGIBLE",
            attribution="PRESENTATION",
            premises_ok=True, goal_ok=True, op_ok=False, l0_l4_ok=False,
            deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code="STALE_REVISION",
            diag_detail=f"Revision {revision_id!r} does not match current context revision {ctx.revision_id!r}.",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=("stale_revision_rejected",),
            excl_reason="STALE_REVISION",
        )

    # Gate 0e: Upstream Model 1 semantic error -> diagnostic handoff to SS1, NEVER train Model 2
    if not ctx.model1_verified:
        m1_handoff = {
            "schema_version": "ss1-diagnostic-handoff/1",
            "target_owner": "SS1",
            "feedback_id": fb_id,
            "problem_id": ctx.problem_id,
            "diagnostic_code": ctx.model1_diagnostic_code or "MODEL1_SEMANTIC_ERROR",
            "train_model2": False,
        }
        return _finalize(
            classification="MODEL1_SEMANTIC_ERROR",
            attribution="MODEL1",
            premises_ok=False, goal_ok=False, op_ok=False, l0_l4_ok=False,
            deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code=ctx.model1_diagnostic_code or "MODEL1_SEMANTIC_MISMATCH",
            diag_detail="Source facts/goals from Model 1 failed grounding; routed to SS1 diagnostic handoff, excluded from Model 2.",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=("model1_semantic_failure_excluded_from_model2",),
            excl_reason="MODEL1_SEMANTIC_ERROR",
            m1_diag=m1_handoff,
        )

    # Gate 0f: Resource limit or inconclusive simulation / timeout
    if simulate_resource_limit:
        return _finalize(
            classification="RESOURCE_LIMITED",
            attribution="M0",
            premises_ok=True, goal_ok=True, op_ok=True, l0_l4_ok=False,
            deps_ok=True, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code="RESOURCE_LIMITED_VERIFICATION",
            diag_detail="Verification search hit bounded work-unit/time resource limit; not classified as mathematical impossibility.",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=("resource_limited_excluded_from_supervised_training",),
            excl_reason="RESOURCE_LIMITED",
        )
    if simulate_inconclusive:
        return _finalize(
            classification="VERIFICATION_INCONCLUSIVE",
            attribution="M0",
            premises_ok=True, goal_ok=True, op_ok=True, l0_l4_ok=False,
            deps_ok=True, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code="VERIFICATION_INCONCLUSIVE",
            diag_detail="Insufficient verification evidence to prove preference or invalidity.",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=("inconclusive_verification_excluded",),
            excl_reason="VERIFICATION_INCONCLUSIVE",
        )

    # Gate 0g: Step editability check (`INITIAL_STEP_NOT_EDITABLE`, `READOUT_STEP_NOT_EDITABLE`, missing step)
    if not info.editable:
        cls, attr = _classify_refusal(info.reason_code, info.reason_code, student_proposal=proposal_env)
        return _finalize(
            classification=cls,
            attribution=attr,
            premises_ok=True, goal_ok=True, op_ok=False, l0_l4_ok=False,
            deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code=info.reason_code,
            diag_detail=f"Step {step_id!r} cannot be edited ({info.reason_code}).",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=(f"non_editable_step:{info.reason_code}",),
            excl_reason=info.reason_code,
        )

    # A report that the step is not needed changes nothing in the scene; whether the goal can do without it is checked
    # when samples are extracted.
    if SE.is_step_deletion_request(edited_instruction):
        return _finalize(
            classification="REDUNDANT_STEP_REPORT",
            attribution="MODEL2",
            premises_ok=True, goal_ok=True, op_ok=True, l0_l4_ok=True,
            deps_ok=True, downstream_ok=True, method_equiv=False, student_safe=True,
            diag_code="REDUNDANT_STEP_REPORT",
            diag_detail="The teacher reports this step as not needed.",
            eligible=effective_perm, elig_status="ELIGIBLE" if effective_perm else "INELIGIBLE",
            elig_reasons=("teacher_reports_a_redundant_step",),
            excl_reason=None if effective_perm else ("PII_DETECTED" if has_pii else "TRAINING_PERMISSION_DENIED"),
        )

    # Gate 1: Execute deterministic Step Editor rebuild on authoritative server Scene3D
    try:
        parsed_intent = SE.parse_vietnamese_construction_step(edited_instruction)
    except SE.StepEditRefusal as exc:
        cls, attr = _classify_refusal(exc.error_code, str(exc), student_proposal=proposal_env)
        return _finalize(
            classification=cls,
            attribution=attr,
            premises_ok=True, goal_ok=True, op_ok=False, l0_l4_ok=False,
            deps_ok=False, downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code=exc.error_code,
            diag_detail=str(exc),
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=(f"parse_refusal:{exc.error_code}",),
            excl_reason=exc.error_code,
        )

    proposed_act = {
        "normalized_text": parsed_intent.normalized_text,
        "registry_operations": list(parsed_intent.registry_operations),
        "clauses": [c.to_dict() for c in parsed_intent.clauses],
        "actor_role": actor_role.strip().lower(),
    }

    before_scene = copy.deepcopy(ctx.scene3d)
    prior_vis = list(((before_scene.get("formation") or {}).get("steps") or [])[max(0, info.step_index - 1)].get("visible_ids") or [])
    try:
        edit_res = SE.execute_step_edit(
            scene3d=copy.deepcopy(before_scene),
            step_id=step_id,
            step_index=info.step_index,
            previous_instruction=prev_instr,
            edited_instruction=edited_instruction,
            target_ids=list(info.target_ids),
            absorbed_ids=[],
            prior_step_ids=prior_vis,
            scene_hooks=DEFAULT_SCENE3D_HOOKS,
        )
    except SE.StepEditRefusal as exc:
        cls, attr = _classify_refusal(exc.error_code, str(exc), student_proposal=proposal_env)
        neg_elig = bool(cls == "VERIFIED_INVALID" and effective_perm and exc.error_code not in _UNSUPPORTED_REFUSAL_CODES)
        return _finalize(
            classification=cls,
            attribution=attr,
            premises_ok=True, goal_ok=True, op_ok=(exc.error_code not in _UNSUPPORTED_REFUSAL_CODES),
            l0_l4_ok=False, deps_ok=(exc.error_code not in ("MISSING_DEPENDENCY", "MISSING_REFERENCE", "CYCLE_DEPENDENCY")),
            downstream_ok=False, method_equiv=False, student_safe=True,
            diag_code=exc.error_code,
            diag_detail=str(exc),
            # Verified mathematical invalid proposals are NEVER eligible for preference training; authorized ones may serve only as negative validation/diagnostic evidence.
            eligible=False,
            elig_status="DIAGNOSTIC_AND_NEGATIVE_VALIDATION_ONLY" if neg_elig else "INELIGIBLE",
            elig_reasons=("verified_invalid_negative_evidence",) if neg_elig else (f"refusal:{exc.error_code}",),
            excl_reason="NEGATIVE_VALIDATION_ONLY_NOT_PREFERENCE_TRAINING" if neg_elig else (
                "PRIVACY_OR_PERMISSION_DENIED" if (has_pii or not training_permission) else exc.error_code
            ),
            diagnostic_storage_eligible=True,
            negative_validation_eligible=neg_elig,
            preference_training_eligible=False,
            proposed_act=proposed_act,
        )

    after_scene = copy.deepcopy(edit_res["scene3d"])
    cont_issues = validate_construction_continuity(after_scene)
    val_ok = bool((edit_res.get("validation_result") or {}).get("passed")) and not cont_issues

    # Independent check: Source premises & Original target goal preserved (C1 + C2 #1,#2)
    premises_ok, goal_ok, premise_note = _check_source_premises_and_goal_preserved(
        ctx,
        before_scene,
        after_scene,
        primary_target_id=str(edit_res.get("primary_target_id") or info.target_ids[0]),
    )

    # Independent check: Student-safe projection (C2 #8)
    synthetic_bundle = {
        "plans": [{
            "method_label": "Chỉnh sửa bước dựng",
            "method_description": parsed_intent.normalized_text,
            "scene3d": after_scene,
            "presentation_step_graph": ctx.presentation_graph.to_dict(),
        }],
        "multiplan_validation": {
            "valid": val_ok,
            "issues": cont_issues,
            "answer_parity_verified": goal_ok,
            "unique_answer": next(iter(ctx.original_answers_exact.values()), "") if ctx.original_answers_exact else "",
        },
    }
    student_bundle = project_student_facing_construction_bundle(synthetic_bundle)
    leak_audit = validate_projected_student_bundle(
        student_bundle,
        target_answers=ctx.original_answers_exact,
        given_texts=(ctx.problem_text,),
    )
    student_safe = bool(leak_audit.get("valid"))

    # Separate exploration (premise/goal mutation) from corrective learning on original problem!
    equiv_info = edit_res.get("equivalence_info") or {}
    if equiv_info.get("geometrically_equivalent") is False and not equiv_info.get("alternative_auxiliary_ids"):
        # An equal answer does not make it the same problem: something later steps or the goal rely on has moved.
        goal_ok = False
    raw_diff = edit_res.get("before_after_diff") or {}
    diff_changed = bool(raw_diff.get("changed")) and not (
        bool(equiv_info.get("primary_equivalent"))
        and not (equiv_info.get("mutated_downstream_ids") or ())
        and not (raw_diff.get("changed_objects") or {})
    )
    phrasing_only = _is_phrasing_only_edit(
        before_scene,
        after_scene,
        edit_res,
        diff_changed=diff_changed,
        prev_instr=prev_instr,
        edited_instruction=edited_instruction,
    )
    if not premises_ok or not goal_ok:
        # Mathematically consistent exploratory edit changing source premise/goal -> NEVER label as original correction
        return _finalize(
            classification="GEOMETRY_MUTATED",
            attribution="PRESENTATION",
            premises_ok=premises_ok,
            goal_ok=goal_ok,
            op_ok=True,
            l0_l4_ok=val_ok,
            deps_ok=True,
            downstream_ok=val_ok,
            method_equiv=False,
            student_safe=student_safe,
            diag_code="EXPLORATORY_PREMISE_OR_GOAL_MUTATION",
            diag_detail=f"Valid exploratory geometry change ({premise_note}, goal_preserved={goal_ok}); excluded from original-problem preference dataset.",
            eligible=False,
            elig_status="INELIGIBLE",
            elig_reasons=("exploratory_premise_mutation_excluded_from_original_preferences",),
            excl_reason="GEOMETRY_MUTATED",
            edit_result=edit_res,
            rebuilt_scene3d=after_scene,
            student_bundle=student_bundle,
            proposed_act=proposed_act,
        )

    # Source premises AND target goal preserved AND L0-L4 continuity valid!
    if not effective_perm:
        reason = "PII_DETECTED" if has_pii else "TRAINING_PERMISSION_DENIED"
        return _finalize(
            classification="NOT_TRAINING_ELIGIBLE",
            attribution="MODEL2" if diff_changed else "PRESENTATION",
            premises_ok=True, goal_ok=True, op_ok=True, l0_l4_ok=val_ok,
            deps_ok=True, downstream_ok=val_ok, method_equiv=not diff_changed, student_safe=student_safe,
            diag_code=reason,
            diag_detail=f"Geometrically verified edit excluded due to {reason} ({','.join(pii_reasons)})." if has_pii else "Explicit training_permission=False.",
            eligible=False, elig_status="INELIGIBLE",
            elig_reasons=(f"permission_or_privacy_denied:{reason}",),
            excl_reason=reason,
            edit_result=edit_res,
            rebuilt_scene3d=after_scene,
            student_bundle=student_bundle,
            proposed_act=proposed_act,
        )

    # Determine correction (another object, or a step that was missing) vs equivalent alternative vs phrasing-only
    if diff_changed or _adds_construction(edit_res, after_scene):
        cls = "VERIFIED_CORRECTION"
        attr = "MODEL2"
        meth_equiv = False
        diag_code = "VERIFIED_CORRECTIVE_EDIT"
    elif phrasing_only:
        return _finalize(
            classification="VERIFIED_EQUIVALENT_ALTERNATIVE",
            attribution="PRESENTATION",
            premises_ok=True,
            goal_ok=True,
            op_ok=True,
            l0_l4_ok=val_ok,
            deps_ok=True,
            downstream_ok=val_ok,
            method_equiv=True,
            student_safe=student_safe,
            diag_code="PHRASING_ONLY_EQUIVALENT",
            diag_detail=f"Server L0-L4 verified phrasing-only edit ({edit_res.get('mode')}); identical geometric operator and operands excluded from Model 2 preference training.",
            eligible=False,
            elig_status="INELIGIBLE",
            elig_reasons=("phrasing_only_edit_excluded_from_model2_training",),
            excl_reason="PHRASING_ONLY_NOT_MODEL2_PREFERENCE",
            diagnostic_storage_eligible=True,
            negative_validation_eligible=False,
            preference_training_eligible=False,
            edit_result=edit_res,
            rebuilt_scene3d=after_scene,
            student_bundle=student_bundle,
            proposed_act=proposed_act,
        )
    else:
        cls = "VERIFIED_EQUIVALENT_ALTERNATIVE"
        attr = "MODEL2"
        meth_equiv = True
        diag_code = "EQUIVALENT_CONSTRUCTION_METHOD"

    elig_auto = bool(val_ok and student_safe and cls in ("VERIFIED_CORRECTION", "VERIFIED_EQUIVALENT_ALTERNATIVE"))
    pref_elig_auto = bool(val_ok and student_safe and cls == "VERIFIED_CORRECTION")
    return _finalize(
        classification=cls,
        attribution=attr,
        premises_ok=True,
        goal_ok=True,
        op_ok=True,
        l0_l4_ok=val_ok,
        deps_ok=True,
        downstream_ok=val_ok,
        method_equiv=meth_equiv,
        student_safe=student_safe,
        diag_code=diag_code,
        diag_detail=f"Server L0-L4 verified ({edit_res.get('mode')}); original premises and target goal preserved.",
        eligible=elig_auto,
        elig_status="ELIGIBLE" if elig_auto else "INELIGIBLE",
        elig_reasons=("server_verified_premises_goal_continuity_student_safe", f"classification:{cls}"),
        excl_reason=None if elig_auto else "STUDENT_PROJECTION_UNSAFE",
        diagnostic_storage_eligible=True,
        negative_validation_eligible=False,
        preference_training_eligible=pref_elig_auto,
        edit_result=edit_res,
        rebuilt_scene3d=after_scene,
        student_bundle=student_bundle,
        proposed_act=proposed_act,
    )
