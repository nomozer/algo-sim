"""Phase B & C audit script:
1. Generates REGISTRY_23_OPERATOR_CONTRACT_AUDIT.json (23-operator mapping & 10-field unmapped audit).
2. Generates HN11_AND_NEGATIVE_CLASSIFICATION_REPORT.json (HN11 dual-path trace, D02/D03/D04 v1 vs v2, §13 complexity bounds).
"""

from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from fractions import Fraction
import json
import os
import pathlib
import sys
import time
from typing import Any

os.environ.setdefault("ALLOW_LIVE_AI", "0")

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT / "backend"
RUN_DIR = resolve_script_out_dir(f"dynamic-construction-planner-model2", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.operators import (  # noqa: E402
    OPERATOR_SPECS,
    verify_operator_contract_compliance,
)
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    execute_operator,
)
from app.simulation.construction.verifier import VerificationError  # noqa: E402
from app.simulation.construction.state import (  # noqa: E402
    GoalSpec,
    PendingConstruction,
    build_initial_frame,
    prune_to_goal_closure,
)
from app.simulation.geometry_functions import registry  # noqa: E402
from scripts import evaluate_axo_construction_v1 as eval_v1  # noqa: E402
from scripts import evaluate_independent_construction_v2 as eval_v2  # noqa: E402
from scripts import evaluate_session2_construction as eval_s2  # noqa: E402


_UNMAPPED_EXACT_METADATA: dict[str, dict[str, Any]] = {
    "op.connect_segment": {
        "registry_gap_reason": "Registry /33 models segments implicitly inside length/measure/midpoint arguments without an explicit constructor node.",
        "proposed_registry_function_id": "segment_between",
        "proposed_registry_signature": {"point_a": "point", "point_b": "point"},
        "promotion_criteria_for_registry_33": "Owner approval to add explicit segment node constructor + distinct-point precondition + Source Gate wording hook.",
    },
    "op.line_through_points": {
        "registry_gap_reason": "Registry /33 references lines inline via 2-point tuples rather than standalone line-object constructor declarations.",
        "proposed_registry_function_id": "line_through",
        "proposed_registry_signature": {"point_a": "point", "point_b": "point"},
        "promotion_criteria_for_registry_33": "Owner approval to expose first-class line declarations in Registry /33 + non-coincident guard.",
    },
    "op.plane_through_three_points": {
        "registry_gap_reason": "Registry /33 represents planes inline via point triplets rather than emitting explicit plane entities.",
        "proposed_registry_function_id": "plane_through_points",
        "proposed_registry_signature": {"point_a": "point", "point_b": "point", "point_c": "point"},
        "promotion_criteria_for_registry_33": "Owner approval to add explicit plane declaration + non-collinear exact determinant guard in Registry /33.",
    },
    "op.deduce_parallel_line_plane_transfer": {
        "registry_gap_reason": "Registry /33 lacks a standalone parallel-transfer distance lemma node; Route D computes distances directly inside ask_distance_* executors.",
        "proposed_registry_function_id": "parallel_line_plane_transfer",
        "proposed_registry_signature": {"line": "line", "plane": "plane", "anchor_point": "point"},
        "promotion_criteria_for_registry_33": "Owner approval to promote theorem certificate node + coplanarity/non-incidence exact check into Registry /33.",
    },
    "op.line_parallel_through_point": {
        "registry_gap_reason": "Registry /33 does not include an auxiliary line construction function through a point parallel to another line.",
        "proposed_registry_function_id": "parallel_line_through_point",
        "proposed_registry_signature": {"point": "point", "reference_line": "line", "label": "str"},
        "promotion_criteria_for_registry_33": "Owner approval + Vietnamese NLU trigger phrases in TypedFactNext /2 + Source Gate quote rules + full Route D regression.",
    },
    "op.plane_through_point_parallel_plane": {
        "registry_gap_reason": "Registry /33 lacks a constructor for an auxiliary plane passing through a point and parallel to a given plane.",
        "proposed_registry_function_id": "plane_parallel_through_point",
        "proposed_registry_signature": {"point": "point", "reference_plane": "plane", "label": "str"},
        "promotion_criteria_for_registry_33": "Owner approval + TypedFactNext /2 schema update + Source Gate & Exact Kernel plane-offset certificate tests.",
    },
    "op.plane_through_line_parallel_line": {
        "registry_gap_reason": "Registry /33 has no primitive for spanning the unique plane through one skew line parallel to a second skew line.",
        "proposed_registry_function_id": "plane_containing_line_parallel_line",
        "proposed_registry_signature": {"containing_line": "line", "parallel_line": "line", "label": "str"},
        "promotion_criteria_for_registry_33": "Owner approval + skew/non-parallel certificate verification + Vietnamese wording grounding suite.",
    },
    "op.plane_through_point_perp_line": {
        "registry_gap_reason": "Registry /33 only checks perpendicularity facts rather than constructing an auxiliary plane orthogonal to a line through a point.",
        "proposed_registry_function_id": "plane_perpendicular_through_point",
        "proposed_registry_signature": {"point": "point", "normal_line": "line", "label": "str"},
        "promotion_criteria_for_registry_33": "Owner approval + Registry /33 handler + non-zero direction vector check + Route D end-to-end tests.",
    },
    "op.common_perpendicular_skew_lines": {
        "registry_gap_reason": "Registry /33 exposes ask_distance_lines scalar measurement but does not materialize the two common-perpendicular foot points as named objects.",
        "proposed_registry_function_id": "common_perpendicular_feet",
        "proposed_registry_signature": {"line1": "line", "line2": "line", "foot1": "point", "foot2": "point"},
        "promotion_criteria_for_registry_33": "Owner approval + skew/coplanar degeneracy guards + named foot point binding in Source Gate.",
    },
}


def build_registry_audit() -> dict[str, Any]:
    compliance = verify_operator_contract_compliance()
    operator_matrix: list[dict[str, Any]] = []
    unmapped_audit: list[dict[str, Any]] = []

    for op_id, spec in OPERATOR_SPECS.items():
        reg_id = spec.registry_function_id
        reg_entry = registry.REGISTRY.get(reg_id) if reg_id else None
        reg_args = list(reg_entry.args.model_fields.keys()) if reg_entry is not None else None
        operator_matrix.append({
            "operator_id": op_id,
            "category": spec.category,
            "registry_function_id": reg_id,
            "registry_entry_verified": reg_entry is not None,
            "registry_entry_kind": reg_entry.kind if reg_entry is not None else None,
            "registry_arg_schema": reg_args,
            "verification_authority_kind": spec.verification_authority_kind,
            "unification_decision": spec.unification_decision,
            "exact_kernel_backing": spec.exact_kernel_backing,
            "input_types": list(spec.input_types),
            "output_types": list(spec.output_types),
            "preconditions": list(spec.preconditions),
            "degeneracy_checks": list(spec.degeneracy_checks),
            "estimated_cost": spec.estimated_cost,
        })
        if reg_id is None:
            meta = _UNMAPPED_EXACT_METADATA[op_id]
            unmapped_audit.append({
                "operator_id": op_id,
                "category": spec.category,
                "unification_decision": spec.unification_decision,
                "verification_authority_kind": spec.verification_authority_kind,
                "registry_gap_reason": meta["registry_gap_reason"],
                "exact_kernel_backing": spec.exact_kernel_backing,
                "proposed_registry_function_id": meta["proposed_registry_function_id"],
                "proposed_registry_signature": meta["proposed_registry_signature"],
                "degeneracy_and_precondition_contract": {
                    "preconditions": list(spec.preconditions),
                    "degeneracy_checks": list(spec.degeneracy_checks),
                },
                "registry_lock_boundary_respect": "registry.py is a locked Session 1 shared contract; no Session 2 edits performed.",
                "promotion_criteria_for_registry_33": meta["promotion_criteria_for_registry_33"],
            })

    return {
        "schema_version": "registry-23-operator-contract-audit/1",
        "compliance_summary": compliance,
        "operator_contract_matrix": operator_matrix,
        "unmapped_operators_detailed_audit": unmapped_audit,
        "unmapped_count": len(unmapped_audit),
    }


def _right_tri_hn11_raw_case() -> dict[str, Any]:
    cases = eval_v2.build_independent_holdout_cases()
    for c in cases:
        if c["case_id"].startswith("HN11"):
            return c
    raise RuntimeError("HN11 case not found in holdout v2")


def _trace_hn11_dual_path() -> dict[str, Any]:
    hn11 = _right_tri_hn11_raw_case()
    dp_v2 = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget()

    # Path 1: exact HN11 wording through Source Gate (no Source Gate relaxation)
    raw_payload_exact = {
        "schema": "typed-facts/2",
        "facts": [
            {"id": "s1", "kind": "solid", "role": "premise", "solid": "S.ABC", "solid_type": "pyramid", "quotes": ["Cho hình chóp S.ABC"]},
            *list(hn11["chart_premises"]),
            {"id": "q1", "kind": "question", "role": "question", "quantity": "volume", "solid": "S.ABC", "quotes": ["Tính thể tích khối chóp S.ABC."]},
        ],
    }
    bridge_raw = bridge_verified_facts_to_construction_input(
        case_id="HN11_path1_raw_source_gate",
        problem_text=f"{hn11['problem_text']} Tính thể tích khối chóp S.ABC.",
        raw_facts_payload=raw_payload_exact,
    )

    # Path 2a: direct pre-verified frame (holdout v2 path)
    frame_direct = build_initial_frame(
        case_id=hn11["case_id"],
        problem_text=hn11["problem_text"],
        solid_spec=hn11["solid_spec"],
        chart_premises=hn11["chart_premises"],
        pending_constructions=list(hn11["pending"]),
    )
    res_direct = dp_v2.plan(frame=frame_direct, goal_spec=hn11["goal_spec"], budget=budget)

    # Path 2b: grounded Source-Gate wording ("đáy ABC là tam giác vuông cân tại B") -> planner v2
    grounded_text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, "
        "AB = a, BC = 3a, SA vuông góc (ABC), SA = a. Tính thể tích khối chóp S.ABC."
    )
    grounded_facts = [
        {"id": "s1", "kind": "solid", "role": "premise", "solid": "S.ABC", "solid_type": "pyramid", "quotes": ["Cho hình chóp S.ABC"]},
        {"id": "f1", "role": "premise", "kind": "right_angle", "at": "B", "points": ["A", "C"], "quotes": ["đáy ABC là tam giác vuông cân tại B"]},
        {"id": "f2", "role": "premise", "kind": "equal_lengths", "points_a": ["B", "A"], "points_b": ["B", "C"], "quotes": ["tam giác vuông cân tại B"]},
        {"id": "f3", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
        {"id": "f4", "role": "premise", "kind": "length", "measure": "segment", "points": ["B", "C"], "value": "3a", "quotes": ["BC = 3a"]},
        {"id": "f5", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc (ABC)"]},
        {"id": "f6", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "a", "quotes": ["SA = a"]},
        {"id": "q1", "kind": "question", "role": "question", "quantity": "volume", "solid": "S.ABC", "quotes": ["Tính thể tích khối chóp S.ABC."]},
    ]
    bridge_grounded = bridge_verified_facts_to_construction_input(
        case_id="HN11_path2_grounded_source_gate",
        problem_text=grounded_text,
        raw_facts_payload={
            "schema": "typed-facts/2",
            "facts": grounded_facts,
        },
    )
    if bridge_grounded.accepted and bridge_grounded.frame is not None and bridge_grounded.goal_spec is not None:
        res_grounded = dp_v2.plan(frame=bridge_grounded.frame, goal_spec=bridge_grounded.goal_spec, budget=budget)
        grounded_status = res_grounded.status
        grounded_failure = res_grounded.failure_code
        grounded_detail = res_grounded.failure_detail
    else:
        grounded_status = f"BRIDGE_BLOCKED:{bridge_grounded.source_gate_code}"
        grounded_failure = bridge_grounded.source_gate_code
        grounded_detail = bridge_grounded.source_gate_reason

    # Path 2c: polygon_shape square conflicting explicit lengths AB=a, BC=2a
    square_frame = build_initial_frame(
        case_id="HN11_square_edge_conflict",
        problem_text="Cho hình chóp S.ABCD có đáy ABCD là hình vuông, AB = a, BC = 2a, SA vuông góc (ABCD), SA = a.",
        solid_spec={
            "solid_name": "S.ABCD",
            "solid_type": "pyramid",
            "apex": "S",
            "base_vertices": ["A", "B", "C", "D"],
            "quote": "Cho hình chóp S.ABCD",
        },
        chart_premises=[
            {"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "square", "points": ["A", "B", "C", "D"], "quotes": ["đáy ABCD là hình vuông"]},
            {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
            {"id": "p3", "role": "premise", "kind": "length", "measure": "segment", "points": ["B", "C"], "value": "2a", "quotes": ["BC = 2a"]},
            {"id": "p4", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C", "D"], "quotes": ["SA vuông góc (ABCD)"]},
            {"id": "p5", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "a", "quotes": ["SA = a"]},
        ],
    )
    res_square = dp_v2.plan(
        frame=square_frame,
        goal_spec=GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"),
        budget=budget,
    )

    return {
        "path1_raw_source_gate_exact_hn11": {
            "accepted": bridge_raw.accepted,
            "source_gate_status": bridge_raw.source_gate_status,
            "source_gate_code": bridge_raw.source_gate_code,
            "source_gate_reason": bridge_raw.source_gate_reason,
            "source_gate_relaxed": False,
        },
        "path2a_direct_holdout_v2_frame": {
            "frame_error_code": frame_direct.error_code,
            "planner_status": res_direct.status,
            "failure_code": res_direct.failure_code,
            "failure_detail": res_direct.failure_detail,
        },
        "path2b_grounded_source_gate_to_v2": {
            "accepted": bridge_grounded.accepted,
            "source_gate_status": bridge_grounded.source_gate_status,
            "source_gate_code": bridge_grounded.source_gate_code,
            "planner_status": grounded_status,
            "failure_code": grounded_failure,
            "failure_detail": grounded_detail,
        },
        "path2c_square_polygon_conflict": {
            "frame_error_code": square_frame.error_code,
            "planner_status": res_square.status,
            "failure_code": res_square.failure_code,
            "failure_detail": res_square.failure_detail,
        },
    }


def _trace_v1_vs_v2_d02_d04() -> list[dict[str, Any]]:
    cases = eval_v1.build_benchmark_cases()
    targets = {c["case_id"]: c for c in cases if c["case_id"].startswith(("D02_", "D03_", "D04_"))}
    dp_v1 = DynamicConstructionPlanner(mode="v1")
    dp_v2 = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget()
    rows: list[dict[str, Any]] = []
    for cid in sorted(targets):
        c = targets[cid]
        frame = build_initial_frame(
            case_id=c["case_id"],
            problem_text=c["problem_text"],
            solid_spec=c["solid_spec"],
            chart_premises=c["chart_premises"],
            pending_constructions=list(c.get("pending") or []),
        )
        r1 = dp_v1.plan(frame=frame, goal_spec=c["goal_spec"], budget=budget)
        r2 = dp_v2.plan(frame=frame, goal_spec=c["goal_spec"], budget=budget)
        rows.append({
            "case_id": cid,
            "v1_expected_status": c["expected_status"],
            "mode_v1_status": r1.status,
            "mode_v1_failure_code": r1.failure_code,
            "mode_v2_status": r2.status,
            "mode_v2_failure_code": r2.failure_code,
            "classification_delta_reason": "v2 separates geometric degeneracy (DEGENERATE_CONSTRUCTION) from algebraic/metric premise inconsistency (CONTRADICTORY_CONSTRAINTS); both fail closed without inventing geometry.",
        })
    return rows


def _run_section13_stress() -> dict[str, Any]:
    txt, sol, prems = eval_v2._cuboid_122()
    dp_v2 = DynamicConstructionPlanner(mode="v2")

    # 1. Depth sweep 2..20 via nested midpoints toward A on AA'
    depth_rows: list[dict[str, Any]] = []
    for depth in (2, 4, 6, 8, 12, 16, 20):
        pending: list[PendingConstruction] = []
        prev = "A'"
        for idx in range(1, depth + 1):
            lbl = f"M{idx}"
            pending.append(PendingConstruction(f"req_{idx}", "op.midpoint_segment", lbl, {"a": "A", "b": prev}))
            prev = lbl
        frame = build_initial_frame(
            case_id=f"S13_depth_{depth}",
            problem_text=txt,
            solid_spec=sol,
            chart_premises=prems,
            pending_constructions=pending,
        )
        goal = GoalSpec("segment_length", {"a": "A", "b": prev}, "a")
        t0 = time.perf_counter()
        res = dp_v2.plan(
            frame=frame,
            goal_spec=goal,
            budget=SearchBudget(max_depth=max(depth + 4, 12), max_expanded_states=300, max_graph_nodes=128, max_wall_clock_ms=5000.0),
        )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        plan0 = res.plans[0] if res.plans else None
        num_bitlen = None
        den_bitlen = None
        if plan0 is not None and isinstance(plan0.answer_exact, dict):
            coef_str = str(plan0.answer_exact.get("coef") or "")
            try:
                frac = Fraction(coef_str)
                num_bitlen = int(abs(frac.numerator)).bit_length()
                den_bitlen = int(frac.denominator).bit_length()
            except ValueError:
                pass
        depth_rows.append({
            "depth": depth,
            "status": res.status,
            "wall_clock_ms": dt_ms,
            "expanded_states": res.telemetry.get("expanded_states"),
            "graph_nodes": len(plan0.proof_graph.nodes) if plan0 else 0,
            "answer": plan0.answer if plan0 else None,
            "answer_exact": plan0.answer_exact if plan0 else None,
            "exact_num_bitlen": num_bitlen,
            "exact_den_bitlen": den_bitlen,
            "all_l0_l4_ok": bool(plan0 and plan0.verification_report.passed),
        })

    # Default SearchBudget(max_depth=8) cleanly fails closed on depth 12 when exceeding cap
    pending12 = [PendingConstruction("r1", "op.midpoint_segment", "M1", {"a": "A", "b": "A'"})]
    for idx in range(2, 13):
        pending12.append(PendingConstruction(f"r{idx}", "op.midpoint_segment", f"M{idx}", {"a": "A", "b": f"M{idx-1}"}))
    frame12 = build_initial_frame(case_id="S13_default_budget_cap", problem_text=txt, solid_spec=sol, chart_premises=prems, pending_constructions=pending12)
    res_cap = dp_v2.plan(frame=frame12, goal_spec=GoalSpec("segment_length", {"a": "A", "b": "M12"}, "a"), budget=SearchBudget())

    # 2. Multi-goal closure & auxiliary pruning
    pending_multi = [
        PendingConstruction("pm", "op.midpoint_segment", "M", {"a": "A", "b": "B"}),
        PendingConstruction("pn", "op.midpoint_segment", "N", {"a": "C", "b": "D"}),
        PendingConstruction("pz_aux", "op.midpoint_segment", "Z_AUX", {"a": "B'", "b": "C'"}),
    ]
    frame_multi = build_initial_frame(case_id="S13_multi_goal_closure", problem_text=txt, solid_spec=sol, chart_premises=prems, pending_constructions=pending_multi)
    res_multi = dp_v2.plan(
        frame=frame_multi,
        goal_specs=(
            GoalSpec("segment_length", {"a": "A", "b": "M"}, "a"),
            GoalSpec("segment_length", {"a": "M", "b": "N"}, "a"),
        ),
        budget=SearchBudget(),
    )
    sample_graph = res_multi.plans[0].proof_graph
    aux_obj_count_before = len(sample_graph.objects)
    pruned_multi = prune_to_goal_closure(sample_graph)
    kept_labels = sorted({obj.label for obj in pruned_multi.objects.values()})
    aux_pruned_ok = "Z_AUX" not in set(kept_labels)

    # 3. Duplicate operator prevention & alias collision safety
    pending_dup = [
        PendingConstruction("dup1", "op.midpoint_segment", "M1", {"a": "A", "b": "B"}),
        PendingConstruction("dup2", "op.midpoint_segment", "M1", {"a": "A", "b": "B"}),
    ]
    frame_dup = build_initial_frame(case_id="S13_dup_and_alias", problem_text=txt, solid_spec=sol, chart_premises=prems, pending_constructions=pending_dup)
    res_dup = dp_v2.plan(frame=frame_dup, goal_spec=GoalSpec("segment_length", {"a": "M1", "b": "C"}, "a"), budget=SearchBudget())

    pending_alias_conflict = [
        PendingConstruction("ac1", "op.midpoint_segment", "M1", {"a": "A", "b": "B"}),
        PendingConstruction("ac2", "op.midpoint_segment", "M1", {"a": "C", "b": "D"}),
    ]
    frame_alias = build_initial_frame(case_id="S13_alias_conflict", problem_text=txt, solid_spec=sol, chart_premises=prems, pending_constructions=pending_alias_conflict)
    res_alias = dp_v2.plan(frame=frame_alias, goal_spec=GoalSpec("segment_length", {"a": "M1", "b": "C'"}, "a"), budget=SearchBudget())

    # 4. Degenerate intersection rejection (direct execute_operator checks)
    def _exec_degen(op_id: str, inputs: dict[str, Any], metric: Any) -> dict[str, Any]:
        try:
            res = execute_operator(op_id, inputs, None, metric)
            return {"ok": bool(res.get("ok", True)), "error_code": res.get("error_code")}
        except VerificationError as exc:
            return {"ok": False, "error_code": exc.code, "level": exc.level, "detail": str(exc)}

    frame_cub = build_initial_frame(case_id="S13_degen_exec", problem_text=txt, solid_spec=sol, chart_premises=prems)
    degen_line_line = _exec_degen("op.intersect_coplanar_lines", {"line1": frame_cub.lines["ln_A_B"], "line2": frame_cub.lines["ln_C_D"]}, frame_cub.chart_metric)
    degen_line_plane = _exec_degen("op.intersect_line_plane", {"line": frame_cub.lines["ln_A'_B'"], "plane": frame_cub.planes["day_ABCD"]}, frame_cub.chart_metric)
    degen_plane_plane = _exec_degen("op.intersect_planes", {"plane1": frame_cub.planes["day_ABCD"], "plane2": frame_cub.planes["day_A'B'C'D'"]}, frame_cub.chart_metric)

    # 5. Multi-plan dedup & invariance (skew lines SA, BD on S.ABCD)
    rs_txt, rs_sol, rs_prems = eval_s2._right_sq_24()
    frame_mp = build_initial_frame(case_id="S13_multiplan", problem_text=rs_txt, solid_spec=rs_sol, chart_premises=rs_prems)
    res_mp = dp_v2.plan(frame=frame_mp, goal_spec=GoalSpec("distance_skew_lines", {"line1": ["S", "A"], "line2": ["B", "D"]}, "a"), budget=SearchBudget(max_plans=3))
    mp_sigs = [tuple(p.operator_lineage) for p in res_mp.plans]
    mp_answers = [p.answer for p in res_mp.plans]

    # 6. Budget exhaustion fail closed
    res_budget = dp_v2.plan(
        frame=frame_mp,
        goal_spec=GoalSpec("distance_skew_lines", {"line1": ["S", "A"], "line2": ["B", "D"]}, "a"),
        budget=SearchBudget(max_expanded_states=1, max_candidate_operators=1, max_depth=1),
    )

    return {
        "depth_sweep_2_to_20": depth_rows,
        "default_depth_cap_depth12_status": res_cap.status,
        "multi_goal_closure": {
            "status": res_multi.status,
            "answers": res_multi.plans[0].answers if res_multi.plans else {},
            "kept_labels": kept_labels,
            "unused_z_aux_pruned": aux_pruned_ok,
            "objects_before_prune": aux_obj_count_before,
            "objects_after_prune": len(pruned_multi.objects),
        },
        "duplicate_and_alias_collision": {
            "duplicate_pending_status": res_dup.status,
            "duplicate_pending_answer": res_dup.plans[0].answer if res_dup.plans else None,
            "conflicting_alias_status": res_alias.status,
            "conflicting_alias_failure_code": res_alias.failure_code,
        },
        "degenerate_intersections": {
            "parallel_coplanar_lines": degen_line_line,
            "parallel_line_plane": degen_line_plane,
            "parallel_planes": degen_plane_plane,
        },
        "multi_plan_dedup": {
            "plan_count": len(res_mp.plans),
            "unique_lineages": len(set(mp_sigs)),
            "answers": mp_answers,
            "all_answers_identical": len(set(mp_answers)) == 1 and len(mp_answers) >= 2,
        },
        "budget_exhaustion": {
            "status": res_budget.status,
            "failure_code": res_budget.failure_code,
            "fail_closed": res_budget.status != "GOAL_VERIFIED",
        },
    }


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    reg_audit = build_registry_audit()
    reg_path = RUN_DIR / "REGISTRY_23_OPERATOR_CONTRACT_AUDIT.json"
    reg_path.write_text(json.dumps(reg_audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    neg_report = {
        "schema_version": "hn11-and-negative-classification-report/1",
        "hn11_dual_path_trace": _trace_hn11_dual_path(),
        "v1_vs_v2_d02_d04_classification_diff": _trace_v1_vs_v2_d02_d04(),
        "section_13_complexity_and_soundness": _run_section13_stress(),
    }
    neg_path = RUN_DIR / "HN11_AND_NEGATIVE_CLASSIFICATION_REPORT.json"
    neg_path.write_text(json.dumps(neg_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("REGISTRY_AUDIT:", reg_audit["compliance_summary"])
    print("HN11_PATH1:", neg_report["hn11_dual_path_trace"]["path1_raw_source_gate_exact_hn11"]["source_gate_code"])
    print("HN11_PATH2A:", neg_report["hn11_dual_path_trace"]["path2a_direct_holdout_v2_frame"]["planner_status"])
    print("HN11_PATH2B:", neg_report["hn11_dual_path_trace"]["path2b_grounded_source_gate_to_v2"]["planner_status"])
    print("DEPTH_SWEEP_OK:", all(r["status"] == "GOAL_VERIFIED" for r in neg_report["section_13_complexity_and_soundness"]["depth_sweep_2_to_20"]))
    print("MULTI_GOAL:", neg_report["section_13_complexity_and_soundness"]["multi_goal_closure"])
    print("ALIAS_DUP:", neg_report["section_13_complexity_and_soundness"]["duplicate_and_alias_collision"])
    print("DEGEN:", neg_report["section_13_complexity_and_soundness"]["degenerate_intersections"])
    print("MULTI_PLAN:", neg_report["section_13_complexity_and_soundness"]["multi_plan_dedup"])
    print("BUDGET:", neg_report["section_13_complexity_and_soundness"]["budget_exhaustion"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
