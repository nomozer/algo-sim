# -*- coding: utf-8 -*-
"""Shared unbiased evaluation, full-plan replay, locked checkpoint loader, and executable promotion gates."""
from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path, PureWindowsPath
import statistics
from typing import Any

from app.simulation.construction import answer_equivalence as AE
from app.simulation.construction import policy as P
from app.simulation.construction.graph import validate_construction_graph
from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def locked_checkpoint_file(manifest_entry: dict[str, Any]) -> Path:
    """Where the checkpoint of a locked manifest entry is now: shipped with the backend, or in the research store.

    The manifest's own `path` records where the file was when it was locked (a worktree or `D:\\tmp` since removed), so
    only its name is used; the bytes are identified by `file_sha256`.
    """
    name = PureWindowsPath(str(manifest_entry["path"])).name
    places = [Path(P.__file__).parent / "policy_artifacts" / name]
    if root := os.environ.get("STORAGE_ROOT"):
        for pattern in ("training/model2/experiments/*/checkpoints", "research/SS2/session-data/*/checkpoints"):
            places += sorted(d / name for d in Path(root).glob(pattern))
    want = str(manifest_entry["file_sha256"])
    found = next((p for p in places if p.is_file() and sha256_file(p) == want), None)
    if found is None:
        raise P.PolicyLoadError("MISSING_MODEL_ARTIFACT", f"{name} ({want[:12]}) is in no known checkpoint folder")
    return found


def load_locked_policy(manifest_entry: dict[str, Any]) -> P.ConstructionPolicy:
    """Load policy strictly verified against locked manifest hashes (never self-hashing)."""
    path = locked_checkpoint_file(manifest_entry)
    exp_file_sha = str(manifest_entry["file_sha256"])
    exp_weights_sha = str(manifest_entry["weights_sha256"])
    exp_model_id = manifest_entry.get("model_id")
    exp_schema = manifest_entry.get("feature_schema")

    pol = P.load_policy_artifact(path, expected_sha256=exp_file_sha)
    actual_w_sha = str(pol.artifact.get("weights_sha256") or "")
    actual_computed_w_sha = P.weights_payload_sha256(pol.artifact)
    if actual_w_sha != exp_weights_sha or actual_computed_w_sha != exp_weights_sha:
        raise P.PolicyLoadError(
            "WEIGHTS_CHECKSUM_MISMATCH",
            f"weights sha256 {actual_w_sha[:16]} != manifest {exp_weights_sha[:16]}",
        )
    actual_model_id = pol.artifact.get("model_id")
    if exp_model_id and actual_model_id != exp_model_id:
        raise P.PolicyLoadError(
            "MODEL_ID_MISMATCH",
            f"model_id {actual_model_id!r} != manifest {exp_model_id!r}",
        )
    actual_schema = pol.artifact.get("feature_schema")
    if exp_schema and actual_schema != exp_schema:
        raise P.PolicyLoadError(
            "FEATURE_SCHEMA_MISMATCH",
            f"feature_schema {actual_schema!r} != manifest {exp_schema!r}",
        )
    return pol


def _strip_pi_coef(coef_str: Any) -> Any:
    s = str(coef_str or "").strip()
    if "π" not in s:
        return None
    rest = s.replace("π", "", 1).strip() or "1"
    if rest.startswith("/"):
        rest = "1" + rest
    return AE._exact(rest)


def oracle_exact_match(
    goal_kind: str,
    ora: str,
    p_ex: dict[str, Any] | None,
    *,
    frame: Any = None,
    goal_spec: Any = None,
) -> bool:
    """Check exact mathematical equivalence between a single goal's oracle string and planner output."""
    from fractions import Fraction

    if not ora or not isinstance(p_ex, dict):
        return False
    if ora.startswith("cos^2="):
        o_c2 = AE._rational_in_unit_interval(ora.split("=", 1)[1])
        p_c2 = AE._planner_cos2(p_ex)
        return o_c2 is not None and p_c2 is not None and o_c2 == p_c2

    area_ex = (
        p_ex["area"]
        if (goal_kind == "construct_curved_section" and isinstance(p_ex.get("area"), dict))
        else p_ex
    )
    if ora.startswith(("R^2=", "r^2=", "r_sec^2=", "circle_r^2=")):
        o_r2 = AE._exact(ora.split("=", 1)[1])
        if o_r2 is None or o_r2[0] < 0 or o_r2[2]:
            return False
        o_r2_sq = o_r2[1]
        dim = area_ex.get("dim")
        coef_s = str(area_ex.get("coef") or "")
        if dim == 1:
            if "circumference" in goal_kind and "π" in coef_s:
                pe = _strip_pi_coef(coef_s)
                if pe is None:
                    return False
                r2_of_p = pe[1] / Fraction(4)
                return (r2_of_p * r2_of_p) == o_r2_sq
            pe = AE._exact(coef_s)
            return pe is not None and (pe[1] * pe[1]) == o_r2_sq
        if dim == 2:
            pe = _strip_pi_coef(coef_s)
            if pe is None:
                return False
            if "surface_area" in goal_kind:
                return (pe[1] / Fraction(16)) == o_r2_sq
            return pe[1] == o_r2_sq
        if dim == 3:
            pe = _strip_pi_coef(coef_s)
            if pe is None:
                return False
            lhs = pe[1] * Fraction(9, 16)
            return (lhs * lhs) == (o_r2_sq * o_r2_sq * o_r2_sq)
        return False
    if ora.startswith(("cyl_rect_chord_sq=", "cone_tri_chord_sq=")):
        if frame is None or not isinstance(area_ex, dict) or area_ex.get("dim") != 2:
            return False
        try:
            h_sq = Fraction(ora.split("=", 1)[1].strip())
        except (ValueError, ZeroDivisionError):
            return False
        if h_sq <= 0:
            return False
        csolids = getattr(frame, "curved_solids", None) or {}
        cs_id = (getattr(goal_spec, "operands", None) or {}).get("curved_solid") if goal_spec is not None else None
        cw = csolids.get(cs_id) if cs_id else (next(iter(csolids.values())) if len(csolids) == 1 else None)
        if cw is None or getattr(cw, "apex_or_top", None) is None:
            return False
        with M.using(frame.chart_metric):
            axis_sq = MS.distance_sq(cw.anchor, cw.apex_or_top)
        expected_area_sq = (
            Fraction(4) * axis_sq * h_sq
            if ora.startswith("cyl_rect_chord_sq=")
            else (axis_sq + (cw.radius_sq - h_sq)) * h_sq
        )
        pe = AE._exact(str(area_ex.get("coef") or ""))
        return pe is not None and not pe[2] and pe[0] > 0 and pe[1] == expected_area_sq
    if ora.startswith("pt("):
        if str(p_ex.get("text") or "").strip() == ora.strip():
            return True
        xyz = p_ex.get("xyz")
        if isinstance(xyz, (list, tuple)) and len(xyz) == 3 and ora.endswith(")"):
            parts = ora[3:-1].split(",")
            if len(parts) == 3:
                op = [AE._exact(s.strip()) for s in parts]
                pp = [AE._exact(str(c).strip()) for c in xyz]
                return all(x is not None for x in op) and all(x is not None for x in pp) and op == pp
        return False
    if ora.startswith("ln("):
        return str(p_ex.get("text") or "").strip() == ora.strip()
    oe = AE._exact(ora)
    pe = AE._exact(str(area_ex.get("coef") or ""))
    if oe is not None and pe is not None:
        return oe == pe
    return str(area_ex.get("text") or "").strip() == ora.strip()


def verify_all_returned_plans(
    frame: Any,
    goal_specs: tuple[Any, ...],
    res: Any,
    *,
    oracle_answers: dict[str, Any] | None = None,
    check_scene3d: bool = True,
) -> dict[str, Any]:
    """Independently replay EVERY plan returned in `res.plans` (never Plan 1 only)."""
    plans = tuple(getattr(res, "plans", ()) or ())
    plans_returned = len(plans)
    plans_replayed = 0
    plans_valid = 0
    plans_failed = 0
    failure_details: list[dict[str, Any]] = []

    bundle = None
    if check_scene3d and plans:
        try:
            bundle = compile_multiplan_scene3d_bundle(frame, plans)
        except Exception as exc:
            failure_details.append({"plan_index": -1, "stage": "bundle_compile", "error": f"{type(exc).__name__}: {exc}"})

    bundle_plans = (bundle.get("plans") or ()) if isinstance(bundle, dict) else ()
    for idx, pl in enumerate(plans):
        pg = getattr(pl, "proof_graph", None)
        if pg is None:
            plans_failed += 1
            failure_details.append({"plan_index": idx, "stage": "missing_proof_graph", "error": "proof_graph is None"})
            continue

        plans_replayed += 1
        g_rep = validate_construction_graph(pg)
        if not g_rep.valid:
            plans_failed += 1
            failure_details.append({"plan_index": idx, "stage": "graph_dag", "codes": list(g_rep.failure_codes)})
            continue

        sc3d = None
        if check_scene3d:
            if idx < len(bundle_plans) and isinstance(bundle_plans[idx], dict):
                sc3d = bundle_plans[idx].get("scene3d")
            if sc3d is None:
                plans_failed += 1
                failure_details.append({"plan_index": idx, "stage": "scene3d_missing", "error": "Compiled Scene3D missing"})
                continue

        v_rep = verify_full_proof_and_scene(pg, frame.chart_metric, scene3d=sc3d, strict_node_replay=True)
        if not v_rep.passed:
            plans_failed += 1
            failure_details.append(
                {
                    "plan_index": idx,
                    "stage": "l0_l4_replay",
                    "failure_code": v_rep.failure_code,
                    "failure_detail": str(v_rep.failure_detail or "")[:160],
                }
            )
            continue

        if oracle_answers:
            p_ex_map = getattr(pl, "answers_exact", None) or {}
            p0_ex = getattr(pl, "answer_exact", None)
            ora_ok = True
            for gi, gs in enumerate(goal_specs):
                ora = oracle_answers.get(str(gi)) or oracle_answers.get(gi)
                if not ora:
                    continue
                p_ex = p_ex_map.get(f"q{gi + 1}") or p_ex_map.get(str(gi)) or (p0_ex if gi == 0 else None)
                if not oracle_exact_match(gs.goal_kind, str(ora), p_ex, frame=frame, goal_spec=gs):
                    ora_ok = False
                    failure_details.append(
                        {
                            "plan_index": idx,
                            "stage": "oracle_mismatch",
                            "goal_idx": gi,
                            "goal_kind": gs.goal_kind,
                            "oracle": str(ora),
                            "got": p_ex,
                        }
                    )
                    break
            if not ora_ok:
                plans_failed += 1
                continue

        plans_valid += 1

    return {
        "plans_returned": plans_returned,
        "plans_replayed": plans_replayed,
        "plans_valid": plans_valid,
        "plans_failed": plans_failed,
        "all_valid": plans_returned == plans_valid and plans_failed == 0 and not any(
            d.get("stage") == "bundle_compile" for d in failure_details
        ),
        "failure_details": failure_details,
    }


def _p95(vals: list[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil(0.95 * len(s))) - 1))
    return round(float(s[idx]), 3)


def compute_unbiased_arm_metrics(
    per_case_rows: list[dict[str, Any]],
    baseline_rows: list[dict[str, Any]] | None = None,
    *,
    par2_ms_cap: float = 2000.0,
) -> dict[str, Any]:
    """Compute all-attempt, common-solved paired, per-case plan deltas, and full-plan replay metrics."""
    pos_rows = [r for r in per_case_rows if r.get("expected_positive", True)]
    neg_rows = [r for r in per_case_rows if not r.get("expected_positive", True)]

    pos_solved = [r for r in pos_rows if r.get("solved_valid")]
    neg_refused = [r for r in neg_rows if r.get("status") != "GOAL_VERIFIED"]
    false_served = [str(r["case_id"]) for r in neg_rows if r.get("status") == "GOAL_VERIFIED"]

    # All-attempt metrics over positive cases (never omit failed attempts)
    all_exp = [float(r.get("expanded_states", 0)) for r in pos_rows]
    all_cand = [float(r.get("candidate_ops", 0)) for r in pos_rows]
    all_ms = [float(r.get("wall_ms", 0.0)) for r in pos_rows]
    censored_ms = [float(r.get("wall_ms", 0.0)) if r.get("solved_valid") else max(float(r.get("wall_ms", 0.0)), par2_ms_cap) * 2.0 for r in pos_rows]
    fp_exp = [float(r["first_plan_expanded"]) for r in pos_solved if r.get("first_plan_expanded") is not None]

    # Solved-only (reported separately only for transparent comparison with legacy bias)
    solved_exp = [float(r.get("expanded_states", 0)) for r in pos_solved]

    failure_counts: dict[str, int] = {}
    unsolved_cases: list[dict[str, Any]] = []
    for r in pos_rows:
        if not r.get("solved_valid"):
            code = str(r.get("failure_code") or r.get("status") or "UNKNOWN")
            failure_counts[code] = failure_counts.get(code, 0) + 1
            unsolved_cases.append({"case_id": r["case_id"], "status": r.get("status"), "code": code})

    plans_returned_total = sum(int(r.get("plans_returned", 0)) for r in per_case_rows)
    plans_replayed_total = sum(int(r.get("plans_replayed", 0)) for r in per_case_rows)
    plans_valid_total = sum(int(r.get("plans_valid", 0)) for r in per_case_rows)
    plans_failed_total = sum(int(r.get("plans_failed", 0)) for r in per_case_rows)

    out: dict[str, Any] = {
        "total_cases": len(per_case_rows),
        "positive_total": len(pos_rows),
        "positive_solved": len(pos_solved),
        "positive_solve_rate": round(len(pos_solved) / len(pos_rows), 4) if pos_rows else 0.0,
        "negative_total": len(neg_rows),
        "negative_refused": len(neg_refused),
        "false_served": false_served,
        "plans_returned_total": plans_returned_total,
        "plans_replayed_total": plans_replayed_total,
        "plans_valid_total": plans_valid_total,
        "plans_failed_total": plans_failed_total,
        "all_attempt_mean_expanded": round(statistics.mean(all_exp), 3) if all_exp else 0.0,
        "all_attempt_median_expanded": round(statistics.median(all_exp), 3) if all_exp else 0.0,
        "all_attempt_mean_candidate_ops": round(statistics.mean(all_cand), 3) if all_cand else 0.0,
        "all_attempt_mean_wall_ms": round(statistics.mean(all_ms), 3) if all_ms else 0.0,
        "all_attempt_wall_p95_ms": _p95(all_ms),
        "censored_par2_wall_ms": round(statistics.mean(censored_ms), 3) if censored_ms else 0.0,
        "solved_only_mean_expanded_legacy_biased": round(statistics.mean(solved_exp), 3) if solved_exp else 0.0,
        "solved_first_plan_mean_expanded": round(statistics.mean(fp_exp), 3) if fp_exp else 0.0,
        "failure_code_counts": dict(sorted(failure_counts.items())),
        "unsolved_positives": unsolved_cases,
        "plans_lost_cases": [],
        "plans_gained_cases": [],
        "solved_gained_cases": [],
        "solved_lost_cases": [],
    }

    if baseline_rows is not None:
        base_by_id = {str(r["case_id"]): r for r in baseline_rows}
        common_pairs = [
            (r, base_by_id[str(r["case_id"])])
            for r in pos_rows
            if r.get("solved_valid") and base_by_id.get(str(r["case_id"]), {}).get("solved_valid")
        ]
        if common_pairs:
            c_exp = [float(r.get("expanded_states", 0)) for r, _ in common_pairs]
            b_exp = [float(b.get("expanded_states", 0)) for _, b in common_pairs]
            c_cand = [float(r.get("candidate_ops", 0)) for r, _ in common_pairs]
            b_cand = [float(b.get("candidate_ops", 0)) for _, b in common_pairs]
            c_ms = [float(r.get("wall_ms", 0.0)) for r, _ in common_pairs]
            b_ms = [float(b.get("wall_ms", 0.0)) for _, b in common_pairs]
            c_fp = [float(r["first_plan_expanded"]) for r, b in common_pairs if r.get("first_plan_expanded") is not None and b.get("first_plan_expanded") is not None]
            b_fp = [float(b["first_plan_expanded"]) for r, b in common_pairs if r.get("first_plan_expanded") is not None and b.get("first_plan_expanded") is not None]
            out["common_solved_count"] = len(common_pairs)
            out["common_mean_expanded"] = round(statistics.mean(c_exp), 3)
            out["common_baseline_mean_expanded"] = round(statistics.mean(b_exp), 3)
            out["common_paired_ratio_expanded"] = round(sum(c_exp) / max(1e-9, sum(b_exp)), 4)
            out["common_mean_candidate_ops"] = round(statistics.mean(c_cand), 3)
            out["common_baseline_mean_candidate_ops"] = round(statistics.mean(b_cand), 3)
            out["common_mean_wall_ms"] = round(statistics.mean(c_ms), 3)
            out["common_baseline_mean_wall_ms"] = round(statistics.mean(b_ms), 3)
            if c_fp and b_fp:
                out["common_first_plan_mean_expanded"] = round(statistics.mean(c_fp), 3)
                out["common_baseline_first_plan_mean_expanded"] = round(statistics.mean(b_fp), 3)
        else:
            out["common_solved_count"] = 0
            out["common_mean_expanded"] = 0.0
            out["common_baseline_mean_expanded"] = 0.0
            out["common_paired_ratio_expanded"] = 1.0

        for r in pos_rows:
            cid = str(r["case_id"])
            b = base_by_id.get(cid)
            if not b:
                continue
            r_ok = bool(r.get("solved_valid"))
            b_ok = bool(b.get("solved_valid"))
            if r_ok and not b_ok:
                out["solved_gained_cases"].append(cid)
            elif b_ok and not r_ok:
                out["solved_lost_cases"].append(cid)
            r_pl = int(r.get("plans_valid", r.get("plans_returned", 0)))
            b_pl = int(b.get("plans_valid", b.get("plans_returned", 0)))
            if r_pl < b_pl:
                out["plans_lost_cases"].append({"case_id": cid, "baseline_plans": b_pl, "candidate_plans": r_pl})
            elif r_pl > b_pl:
                out["plans_gained_cases"].append({"case_id": cid, "baseline_plans": b_pl, "candidate_plans": r_pl})

    return out


def evaluate_promotion_gate(
    candidate_metrics: dict[str, Any],
    baseline_m0: dict[str, Any],
    frozen_ms_v1: dict[str, Any],
    frozen_93d: dict[str, Any],
    forgetting_controls: dict[str, dict[str, Any]],
    invariance_audit: dict[str, Any],
    gate_spec: dict[str, Any],
) -> dict[str, Any]:
    """Executable mandatory promotion gate enforcing ALL locked criteria (no single-metric bypass)."""
    min_exp_red = float(gate_spec.get("min_expansion_reduction_vs_m0", 0.05))
    max_lat_ratio = float(gate_spec.get("max_latency_p95_ratio", 1.15))

    forgetting_ok = bool(forgetting_controls)
    for name, ctrl in forgetting_controls.items():
        if len(ctrl.get("false_served") or ()) > 0:
            forgetting_ok = False
        if int(ctrl.get("plans_failed_total", 0)) > 0:
            forgetting_ok = False
        if "min_positive_solved" in ctrl and int(ctrl.get("positive_solved", 0)) < int(ctrl["min_positive_solved"]):
            forgetting_ok = False
        if "min_negative_refused" in ctrl and int(ctrl.get("negative_refused", 0)) < int(ctrl["min_negative_refused"]):
            forgetting_ok = False
        if len(ctrl.get("plans_lost_cases") or ()) > 0:
            forgetting_ok = False

    base_all_exp = float(baseline_m0.get("all_attempt_mean_expanded", 0.0))
    cand_all_exp = float(candidate_metrics.get("all_attempt_mean_expanded", 0.0))
    best_frozen_exp = min(
        float(frozen_ms_v1.get("all_attempt_mean_expanded", float("inf"))),
        float(frozen_93d.get("all_attempt_mean_expanded", float("inf"))),
    )
    lat_cap = max_lat_ratio * max(
        float(baseline_m0.get("all_attempt_wall_p95_ms", 0.0)),
        float(frozen_ms_v1.get("all_attempt_wall_p95_ms", 0.0)),
    )

    checks = {
        "f5_invariance": bool(invariance_audit.get("f5_all_invariances_passed") is True),
        "zero_pre_execution_leakage": int(invariance_audit.get("pre_execution_leak_count", 1)) == 0,
        "zero_wrong_served": len(candidate_metrics.get("false_served") or ()) == 0,
        "positive_coverage_non_inferior": (
            int(candidate_metrics.get("positive_solved", 0)) >= int(baseline_m0.get("positive_solved", 0))
            and int(candidate_metrics.get("positive_solved", 0)) >= max(int(frozen_ms_v1.get("positive_solved", 0)), int(frozen_93d.get("positive_solved", 0)))
        ),
        "negative_refusal_100pct": (
            int(candidate_metrics.get("negative_refused", 0)) == int(candidate_metrics.get("negative_total", 0))
        ),
        "zero_per_case_plan_loss": len(candidate_metrics.get("plans_lost_cases") or ()) == 0,
        "all_plan_replay_100pct": (
            int(candidate_metrics.get("plans_returned_total", 0)) > 0
            and int(candidate_metrics.get("plans_replayed_total", 0)) == int(candidate_metrics.get("plans_returned_total", 0))
            and int(candidate_metrics.get("plans_valid_total", 0)) == int(candidate_metrics.get("plans_returned_total", 0))
            and int(candidate_metrics.get("plans_failed_total", 0)) == 0
        ),
        "search_effort_reduction_met": (
            base_all_exp > 0.0
            and cand_all_exp <= (1.0 - min_exp_red) * base_all_exp
            and cand_all_exp < best_frozen_exp
            and float(candidate_metrics.get("common_paired_ratio_expanded", 1.0)) <= 1.0
        ),
        "runtime_non_inferiority": float(candidate_metrics.get("all_attempt_wall_p95_ms", float("inf"))) <= lat_cap,
        "zero_forgetting": forgetting_ok,
    }
    failed = [k for k, v in checks.items() if not v]
    promote = len(failed) == 0
    return {
        "checks": checks,
        "failed_checks": failed,
        "promote": promote,
        "verdict": "PROMOTE_OPT_IN_RESEARCH_PROFILE" if promote else "NO_REPRODUCIBLE_LEARNING_GAIN",
    }
