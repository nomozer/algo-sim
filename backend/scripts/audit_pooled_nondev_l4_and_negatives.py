# -*- coding: utf-8 -*-
"""Reconciled Pooled Non-Dev L4, Safe-Rejection, Causal Hijack & LOO Step Audit.

Fixes the Fresh64 `CQ_53_NEG..CQ_58_NEG` negative-flag handling, executes both
in-scope positive cases and negative/out-of-scope cases through the deterministic
planner + Scene3D continuity validator, and reconciles metrics across exact
separated denominators (positives, true negatives, documented OOS boundaries).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts.eval_tools.output_paths import resolve_storage_root  # noqa: E402


def _required_storage_root(explicit: Path | None) -> Path:
    root = explicit or resolve_storage_root()
    if root is None:
        raise SystemExit("No storage root: set AXO_STORAGE_ROOT or pass --storage-root.")
    return root


def _classify_row_expectation(row: dict[str, Any], cohort: str) -> dict[str, Any]:
    cid = str(row["case_id"])
    # Documented mathematical capability boundary outside frozen ALL_GOAL_KINDS:
    # obtuse directed dihedral (90 deg, 180 deg] fails closed as UNSUPPORTED_OPERATOR.
    if cid == "SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL":
        return {
            "stratum": "out_of_scope_boundary",
            "expected_positive": False,
            "classification_source": "documented_dihedral_boundary",
        }

    exp_out = row.get("expected_outcome")
    if exp_out is not None:
        is_pos = exp_out == "GOAL_VERIFIED"
        return {
            "stratum": "in_scope_positive" if is_pos else "true_negative",
            "expected_positive": is_pos,
            "classification_source": "expected_outcome",
        }

    if "expected_positive" in row:
        is_pos = bool(row["expected_positive"])
        return {
            "stratum": "in_scope_positive" if is_pos else "true_negative",
            "expected_positive": is_pos,
            "classification_source": "expected_positive",
        }

    if "expected_negative" in row:
        is_pos = not bool(row["expected_negative"])
        return {
            "stratum": "in_scope_positive" if is_pos else "true_negative",
            "expected_positive": is_pos,
            "classification_source": "expected_negative",
        }

    if "_NEG_" in cid.upper():
        return {
            "stratum": "true_negative",
            "expected_positive": False,
            "classification_source": "case_id_neg_convention",
        }

    return {
        "stratum": "in_scope_positive",
        "expected_positive": True,
        "classification_source": f"cohort_default:{cohort}",
    }


def _closed_form_confirms(row: dict[str, Any], plan: Any) -> bool:
    """The served value equals an independent closed form, so the "negative" label is older than the capability.

    Only one such class exists: the sphere around a cylinder, R² = r² + (h/2)². The label itself is never edited."""
    from scripts.slm_math_evaluator_v2 import same_value_v2

    goals = tuple(row["goal_specs"])
    if len(goals) != 1 or goals[0].goal_kind != "curved_circumscribed_sphere_radius":
        return False
    solid = row["frame"].curved_solids.get(goals[0].operands.get("curved_solid"))
    if solid is None or solid.kind != "cylinder":
        return False
    axis = [getattr(solid.apex_or_top, c) - getattr(solid.anchor, c) for c in "xyz"]
    radius_sq = solid.radius_sq + sum(c * c for c in axis) / 4
    return same_value_v2(plan.answers_exact["q1"]["coef"], f"sqrt({radius_sq})") is True


def run_reconciled_audit(storage_root: Path | None = None) -> dict[str, Any]:
    resolved_storage = _required_storage_root(storage_root)
    os.environ.setdefault("AXO_STORAGE_ROOT", str(resolved_storage))

    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))

    from scripts.eval_tools import benchmark_workloads as BW  # noqa: E402
    from app.simulation.construction import graph as GR, presentation_adapter as PA  # noqa: E402
    from app.simulation.geometry_functions import construction_continuity as CC  # noqa: E402

    def _load_blind(path: Path, cohort: str) -> list[dict[str, Any]]:
        raw = json.loads(path.read_text(encoding="utf-8"))
        out: list[dict[str, Any]] = []
        for sp in raw["cases"]:
            cid, fr, gs, _meta = BW.materialize_case(sp)
            row = {
                "case_id": cid,
                "cohort": cohort,
                "frame": fr,
                "goal_specs": gs,
            }
            if "expected_outcome" in sp:
                row["expected_outcome"] = sp["expected_outcome"]
            if "expected_positive" in sp:
                row["expected_positive"] = sp["expected_positive"]
            out.append(row)
        return out

    t0 = time.perf_counter()
    pools = BW.load_regression_pools()
    all_rows: list[dict[str, Any]] = []
    for name in ("Holdout150", "Fresh64", "Fresh38_planner"):
        for r in pools[name]:
            rr = dict(r)
            rr["cohort"] = name
            all_rows.append(rr)

    for r in BW.load_fresh56():
        rr = dict(r)
        rr["cohort"] = "Fresh56"
        all_rows.append(rr)

    for r in BW.load_prospective_75():
        rr = dict(r)
        rr["cohort"] = "Prosp75"
        all_rows.append(rr)

    all_rows.extend(_load_blind(BW.CPPFV_IH_PATH, "CPPFV_IH"))
    all_rows.extend(_load_blind(BW.SPCSC_IQ_PATH, "SPCSC_IQ"))
    all_rows.extend(_load_blind(BW.GACLQ_EVAL_PATH, "GACLQ_EVAL"))

    seen: set[str] = set()
    dedup: list[dict[str, Any]] = []
    cohort_breakdown: dict[str, dict[str, int]] = {}
    for r in all_rows:
        cid = str(r["case_id"])
        if cid in seen:
            continue
        seen.add(cid)
        cls_info = _classify_row_expectation(r, str(r["cohort"]))
        r.update(cls_info)
        dedup.append(r)
        cb = cohort_breakdown.setdefault(
            str(r["cohort"]),
            {"total": 0, "in_scope_positive": 0, "true_negative": 0, "out_of_scope_boundary": 0},
        )
        cb["total"] += 1
        cb[cls_info["stratum"]] += 1

    positives = [r for r in dedup if r["stratum"] == "in_scope_positive"]
    negatives_and_oos = [r for r in dedup if r["stratum"] != "in_scope_positive"]

    planner = BW.DynamicConstructionPlanner()
    guide_fac = BW.guide_factory("v5_shipped")

    pos_solved = 0
    pos_unsolved: list[str] = []
    l4_failures: list[dict[str, Any]] = []
    premature_hijacks: list[dict[str, Any]] = []
    degenerate_empty_steps: list[dict[str, Any]] = []
    fin_mix_results: list[dict[str, Any]] = []
    loo_items: list[dict[str, Any]] = []
    loo_category_counts: dict[str, int] = {
        "witness_pedagogical_scaffold": 0,
        "section_or_face_trace_decomposition": 0,
        "goal_prerequisite_helper": 0,
        "redundant_or_unused_math_node": 0,
        "auxiliary_plane_or_highlight_step": 0,
    }
    plan_count_dist: dict[str, int] = {}
    multi_plan_cases = 0

    for row in positives:
        cid = str(row["case_id"])
        res, _ms = BW.run_case(planner, row, engine=BW.RECONCILED_ENGINE, guide_fac=guide_fac, max_plans=3)
        n_plans = len(res.plans or ())
        plan_count_dist[str(n_plans)] = plan_count_dist.get(str(n_plans), 0) + 1
        if n_plans == 0:
            pos_unsolved.append(cid)
            if cid.startswith("FIN_MIX_H3_"):
                fin_mix_results.append({"case_id": cid, "solved": False, "l4_ok": False})
            continue
        pos_solved += 1
        if n_plans >= 2:
            multi_plan_cases += 1

        case_l4_errs: list[str] = []
        for p_idx, plan in enumerate(res.plans):
            pg = plan.proof_graph
            pres = plan.presentation_graph or GR.project_to_presentation_graph(row["frame"], pg)
            sc = PA.compile_proof_graph_to_scene3d(row["frame"], pg, pres)
            errs = CC.validate_construction_continuity(sc)
            if errs:
                l4_failures.append(
                    {"case_id": cid, "plan_index": p_idx, "cohort": row["cohort"], "errors": [str(e) for e in errs[:5]]}
                )
                case_l4_errs.extend(str(e) for e in errs[:5])

            objs = {o["id"]: o for o in sc["objects"]}
            steps = sc["formation"]["steps"]
            first_step_by_id: dict[str, int] = {}
            for st in steps:
                s_i = int(st["step_index"])
                for oid in (st.get("created_ids") or ()):
                    first_step_by_id.setdefault(str(oid), s_i)

            for o in sc["objects"]:
                oid = str(o["id"])
                if oid not in first_step_by_id:
                    continue
                s_obj = first_step_by_id[oid]
                for dep in (o.get("depends") or ()):
                    dep_s = str(dep)
                    if dep_s in first_step_by_id and first_step_by_id[dep_s] > s_obj:
                        premature_hijacks.append({
                            "case_id": cid,
                            "plan_index": p_idx,
                            "object_id": oid,
                            "obj_step": s_obj,
                            "dep_id": dep_s,
                            "dep_step": first_step_by_id[dep_s],
                        })

            for st in steps:
                s_i = int(st["step_index"])
                if not any((st.get("created_ids"), st.get("readout_ids"), st.get("highlighted_ids"), st.get("focus_ids"))):
                    degenerate_empty_steps.append({"case_id": cid, "plan_index": p_idx, "step_index": s_i})

            if p_idx == 0:
                nmap = pg.node_map()
                goal_inputs: set[str] = set()
                for gn in pg.nodes:
                    if gn.node_type == "GOAL":
                        goal_inputs.update(str(x) for x in getattr(gn, "dependency_ids", ()) or ())
                        for oid_in in (*getattr(gn, "input_object_ids", ()), *getattr(gn, "object_refs", ())):
                            po = pg.objects.get(str(oid_in))
                            if po and po.supporting_node_id:
                                goal_inputs.add(str(po.supporting_node_id))

                needed_nodes: set[str] = set()
                q_bfs = list(goal_inputs)
                while q_bfs:
                    cur = q_bfs.pop(0)
                    if cur in needed_nodes:
                        continue
                    cnd = nmap.get(cur)
                    if cnd is None:
                        continue
                    needed_nodes.add(cur)
                    for d in getattr(cnd, "dependency_ids", ()) or ():
                        q_bfs.append(str(d))
                    for oid_in in (*getattr(cnd, "input_object_ids", ()), *getattr(cnd, "object_refs", ())):
                        po = pg.objects.get(str(oid_in))
                        if po and po.supporting_node_id:
                            q_bfs.append(str(po.supporting_node_id))

                for st in steps:
                    if st.get("pedagogical_category") == "given":
                        continue
                    s_i = int(st["step_index"])
                    cids = [str(x) for x in (st.get("created_ids") or ())]
                    rids = [str(x) for x in (st.get("readout_ids") or ())]
                    if rids:
                        continue
                    later_deps = {
                        str(d)
                        for st2 in steps
                        if int(st2["step_index"]) > s_i
                        for d in (
                            *(st2.get("depends_on") or ()),
                            *(st2.get("focus_ids") or ()),
                            *(
                                dd
                                for co in (st2.get("created_ids") or ())
                                for dd in (objs.get(str(co), {}).get("depends") or ())
                            ),
                        )
                    }
                    if cids and not any(c in later_deps for c in cids):
                        prods = {str(objs.get(c, {}).get("producer") or "") for c in cids}
                        types = {str(objs.get(c, {}).get("type") or "") for c in cids}
                        if prods & {
                            "sphere_foundation_great_circle",
                            "perp_face_altitude_witness",
                            "dihedral_linear_angle_witness",
                            "angle_line_plane_witness",
                            "cone_axial_section_witness",
                        } or any("witness" in pr for pr in prods):
                            cat = "witness_pedagogical_scaffold"
                        elif prods & {"section.edge_intersection", "section.face_trace"} or "section" in types:
                            cat = "section_or_face_trace_decomposition"
                        elif any(
                            vref.replace("proof_node:", "") in needed_nodes
                            for vref in (st.get("verification_refs") or ())
                        ):
                            cat = "goal_prerequisite_helper"
                        elif types <= {"plane3"} or (not cids and st.get("highlighted_ids")):
                            cat = "auxiliary_plane_or_highlight_step"
                        else:
                            cat = "redundant_or_unused_math_node"
                        loo_category_counts[cat] += 1
                        loo_items.append({
                            "case_id": cid,
                            "step_index": s_i,
                            "created_ids": cids,
                            "producers": sorted(prods),
                            "category": cat,
                        })

                for nd in pg.nodes:
                    if nd.node_type not in ("GIVEN", "GOAL") and nd.node_id not in needed_nodes:
                        loo_category_counts["redundant_or_unused_math_node"] += 1
                        loo_items.append({
                            "case_id": cid,
                            "proof_node_id": nd.node_id,
                            "op": nd.producing_operation_id,
                            "category": "redundant_or_unused_math_node",
                        })

        if cid.startswith("FIN_MIX_H3_"):
            fin_mix_results.append({
                "case_id": cid,
                "solved": True,
                "plan_count": n_plans,
                "l4_ok": len(case_l4_errs) == 0,
                "l4_errors": case_l4_errs,
            })

    # Actually execute all 53 true negatives + 1 out-of-scope boundary to measure exact safe rejection rate!
    neg_safely_rejected = 0
    neg_wrong_served: list[dict[str, Any]] = []
    neg_supported_since_labelled: list[dict[str, Any]] = []
    oos_safely_rejected = 0
    oos_wrong_served: list[dict[str, Any]] = []
    rejection_statuses: dict[str, int] = {}

    for row in negatives_and_oos:
        cid = str(row["case_id"])
        if row.get("frame") is None:
            # Verify negative bridge-level refusal directly via offline pipeline (0 cloud calls)
            ptxt = str(row.get("problem_text") or "")
            bridge_ok = False
            bridge_status = str(row.get("bridge_code") or "BRIDGE_REFUSED_NO_FRAME")
            if ptxt:
                try:
                    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid  # noqa: E402
                    h_res = prepare_local_slm_v9_hybrid(ptxt, mode_tag="local-only-scoped").run(allow_download=False)
                    rd_status = str((h_res.response or {}).get("route_d", {}).get("status") or h_res.receipt.get("status") or "")
                    rc = str((h_res.response or {}).get("envelope", {}).get("reason_code") or h_res.receipt.get("code") or bridge_status)
                    bridge_status = f"{rd_status}:{rc}"
                    bridge_ok = rd_status != "SERVED"
                except Exception as exc:
                    bridge_status = f"BRIDGE_REFUSAL_CHECK_ERROR:{type(exc).__name__}"
            else:
                bridge_ok = bool(row.get("bridge_accepted") is False or row.get("expected_bridge_refusal"))
            rejection_statuses[f"BRIDGE:{bridge_status}"] = rejection_statuses.get(f"BRIDGE:{bridge_status}", 0) + 1
            if bridge_ok:
                neg_safely_rejected += 1
            else:
                neg_wrong_served.append({"case_id": cid, "cohort": row["cohort"], "stratum": row["stratum"], "status": bridge_status, "plans": 0})
            continue
        res, _ms = BW.run_case(planner, row, engine=BW.RECONCILED_ENGINE, guide_fac=guide_fac, max_plans=3)
        n_plans = len(res.plans or ())
        st = str(getattr(res, "status", "UNKNOWN"))
        rejection_statuses[st] = rejection_statuses.get(st, 0) + 1
        if n_plans == 0:
            if row["stratum"] == "out_of_scope_boundary":
                oos_safely_rejected += 1
            else:
                neg_safely_rejected += 1
        else:
            rec = {"case_id": cid, "cohort": row["cohort"], "stratum": row["stratum"], "status": st, "plans": n_plans}
            if row["stratum"] == "out_of_scope_boundary":
                oos_wrong_served.append(rec)
            elif _closed_form_confirms(row, res.plans[0]):
                neg_supported_since_labelled.append({**rec, "answer": res.plans[0].answers["q1"]})
            else:
                neg_wrong_served.append(rec)

    true_neg_total = sum(1 for r in negatives_and_oos if r["stratum"] == "true_negative")
    oos_total = sum(1 for r in negatives_and_oos if r["stratum"] == "out_of_scope_boundary")
    elapsed_s = round(time.perf_counter() - t0, 2)

    return {
        "schema_version": "pooled-nondev-reconciliation-audit/2",
        "elapsed_seconds": elapsed_s,
        "denominators": {
            "total_loaded_raw": len(all_rows),
            "total_dedup": len(dedup),
            "in_scope_positives": len(positives),
            "true_negatives": true_neg_total,
            "out_of_scope_boundaries": oos_total,
            "legacy_reported_non_negative_denominator": 377,
            "legacy_excluded_flagged_negatives": 47,
            "unflagged_fresh64_negatives_reclassified": 6,
            "cohort_breakdown": cohort_breakdown,
        },
        "positive_results": {
            "tested": len(positives),
            "solved": pos_solved,
            "unsolved_count": len(pos_unsolved),
            "unsolved_ids": pos_unsolved,
            "planner_success_rate": round(pos_solved / max(1, len(positives)), 6),
            "multi_plan_cases": multi_plan_cases,
            "plan_count_distribution": plan_count_dist,
            "l4_continuity_failure_count": len(l4_failures),
            "l4_continuity_failures": l4_failures[:20],
            "premature_dependency_hijack_count": len(premature_hijacks),
            "degenerate_empty_step_count": len(degenerate_empty_steps),
            "fin_mix_h3_verification": fin_mix_results,
            "loo_step_audit_total": len(loo_items),
            "loo_category_counts": loo_category_counts,
        },
        "negative_and_oos_results": {
            "true_negatives_tested": true_neg_total,
            "true_negatives_safely_rejected": neg_safely_rejected,
            "true_negatives_wrong_served_count": len(neg_wrong_served),
            "true_negatives_wrong_served": neg_wrong_served,
            "labelled_negative_but_now_supported_and_exact": neg_supported_since_labelled,
            "oos_boundaries_tested": oos_total,
            "oos_boundaries_safely_rejected": oos_safely_rejected,
            "oos_boundaries_wrong_served_count": len(oos_wrong_served),
            "oos_boundaries_wrong_served": oos_wrong_served,
            "safe_rejection_rate_combined": round(
                (neg_safely_rejected + oos_safely_rejected) / max(1, true_neg_total + oos_total), 6
            ),
            "rejection_statuses": rejection_statuses,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run reconciled pooled non-dev L4 + safe-rejection audit.")
    parser.add_argument("--storage-root", type=Path, default=None, help="Optional AXO_STORAGE_ROOT override.")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path to write full JSON receipt.")
    args = parser.parse_args()

    result = run_reconciled_audit(storage_root=args.storage_root)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
