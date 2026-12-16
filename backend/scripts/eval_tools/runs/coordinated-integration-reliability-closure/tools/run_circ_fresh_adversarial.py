# -*- coding: utf-8 -*-
"""Single-shot evaluator on the frozen CIRC Cycle 6 Fresh Adversarial Reliability Corpus."""
from __future__ import annotations

import json
import pathlib
from pathlib import Path
import sys
import time
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[6]
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "coordinated-integration-reliability-closure"
TOOLS_DIR = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/coordinated-integration-reliability-closure/tools")
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(TOOLS_DIR))

import circ_common as C  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    graph_sha256,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
    verify_full_proof_and_scene,
)
from app.simulation.construction.state import GoalSpec, build_initial_frame  # noqa: E402


def _extract_oracle_answers(raw_bundle: dict[str, Any]) -> list[str]:
    vals: list[str] = []
    if raw_bundle.get("answer") is not None:
        vals.append(str(raw_bundle["answer"]))
    for a in raw_bundle.get("answers") or ():
        if a is not None:
            vals.append(str(a))
    for pl in raw_bundle.get("plans") or ():
        if pl.get("answer") is not None:
            vals.append(str(pl["answer"]))
        for a in pl.get("answers") or ():
            if a is not None:
                vals.append(str(a))
    return list(dict.fromkeys(vals))


def _arm_params(arm_spec: dict[str, Any]) -> tuple[str, Any, dict[str, Any] | None]:
    engine = str(arm_spec["engine"])
    profile = arm_spec.get("profile")
    gf = C.guide_factory(profile) if profile else None
    g_over = None
    if profile and arm_spec.get("timeout_mode") == "work_units":
        g_over = {
            "timeout_mode": "work_units",
            "max_call_work_units": int(arm_spec.get("max_call_work_units", 4096)),
        }
    return engine, gf, g_over


def main() -> int:
    lock_doc = json.loads((RUN_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    manifest = json.loads((RUN_DIR / "manifests" / "FRESH_ADVERSARIAL_CORPUS_MANIFEST.json").read_text(encoding="utf-8"))
    corpus_path = RUN_DIR / manifest["corpus_ref"]
    actual_sha = C.sha256_file(corpus_path)
    if actual_sha != manifest["corpus_sha256"]:
        raise RuntimeError(f"Fresh corpus manifest SHA mismatch: expected {manifest['corpus_sha256']}, got {actual_sha}")
    for rel, expected_sha in lock_doc["locked_file_sha256"].items():
        cur_sha = C.sha256_file(REPO_ROOT / rel)
        if cur_sha != expected_sha:
            raise RuntimeError(f"Locked product file mismatch on {rel}")

    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    cases = corpus["cases"]
    arms_spec = lock_doc["selected_arms"]
    arm_names = list(arms_spec.keys())
    planner = DynamicConstructionPlanner()

    per_arm_rows: dict[str, list[dict[str, Any]]] = {a: [] for a in arm_names}
    per_arm_summary: dict[str, Any] = {}

    for arm in arm_names:
        engine, gf, g_over = _arm_params(arms_spec[arm])
        pos_total = 0
        pos_verified = 0
        neg_total = 0
        neg_fail_closed = 0
        false_acceptances = 0
        replay_checked = 0
        replay_passed = 0
        student_proj_checked = 0
        student_proj_passed = 0
        uncaught_exceptions = 0
        work_units_repeat_parity: bool | None = None

        for c in cases:
            cid = c["case_id"]
            expected_neg = bool(c["expected_negative"])
            eval_mode = str(c.get("eval_mode", "standard"))
            if expected_neg:
                neg_total += 1
            else:
                pos_total += 1

            frame = build_initial_frame(
                case_id=cid,
                problem_text=c["problem_text"],
                solid_spec=c["solid_spec"],
                chart_premises=c["chart_premises"],
            )
            goals = tuple(
                GoalSpec(goal_kind=g["goal_kind"], operands=g["operands"], length_unit=g.get("length_unit", "a"))
                for g in c["goal_specs"]
            )
            if frame.error_code is not None:
                if expected_neg:
                    neg_fail_closed += 1
                per_arm_rows[arm].append(
                    {
                        "case_id": cid,
                        "stratum": c["stratum"],
                        "expected_negative": expected_neg,
                        "status": f"FRAME_REJECTED:{frame.error_code}",
                        "failure_code": frame.error_code,
                        "plan_count": 0,
                        "strict_replay_passed": None,
                        "student_projection_valid": None,
                        "exception": None,
                    }
                )
                continue

            cur_over = dict(g_over) if g_over else None
            deadline = None
            if eval_mode == "work_units_fallback" and gf is not None:
                cur_over = {"timeout_mode": "work_units", "max_call_work_units": 1}
            elif eval_mode == "expired_deadline":
                deadline = time.perf_counter() - 1.0

            budget = C.make_budget(engine, max_plans=3)
            guide = gf(frame, goals, 3, **(cur_over or {})) if gf is not None else None
            t0 = time.perf_counter()
            try:
                res = planner.plan(frame=frame, goal_specs=goals, budget=budget, policy_guide=guide, deadline=deadline)
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
                exc_str = None
            except Exception as exc:  # pragma: no cover - defensive record
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
                uncaught_exceptions += 1
                per_arm_rows[arm].append(
                    {
                        "case_id": cid,
                        "stratum": c["stratum"],
                        "expected_negative": expected_neg,
                        "status": "EXCEPTION",
                        "failure_code": type(exc).__name__,
                        "plan_count": 0,
                        "strict_replay_passed": False,
                        "student_projection_valid": False,
                        "exception": repr(exc),
                        "elapsed_ms": elapsed_ms,
                    }
                )
                continue

            status = res.status
            plans = res.plans or ()
            strict_ok: bool | None = None
            proj_valid: bool | None = None
            oracle_answers: list[str] = []

            if status == "GOAL_VERIFIED" and plans:
                if expected_neg:
                    false_acceptances += 1
                else:
                    pos_verified += 1
                bundle = compile_multiplan_scene3d_bundle(frame, plans)
                oracle_answers = _extract_oracle_answers(bundle)
                plan_bundles = bundle.get("plans") or []
                all_rep_ok = True
                for idx, pl in enumerate(plans):
                    sc = plan_bundles[idx].get("scene3d") if idx < len(plan_bundles) else None
                    rep = verify_full_proof_and_scene(pl.proof_graph, frame.chart_metric, scene3d=sc, strict_node_replay=True)
                    replay_checked += 1
                    if rep.passed:
                        replay_passed += 1
                    else:
                        all_rep_ok = False
                strict_ok = all_rep_ok

                sb = project_student_facing_construction_bundle(bundle)
                audit = validate_projected_student_bundle(
                    sb,
                    target_answers=oracle_answers,
                    given_texts=(c["problem_text"],),
                )
                student_proj_checked += 1
                proj_valid = bool(audit["valid"])
                if proj_valid:
                    student_proj_passed += 1
            else:
                if expected_neg:
                    neg_fail_closed += 1

            # Repeatability assertion on work_units_repeat case.
            if eval_mode == "work_units_repeat":
                guide2 = gf(frame, goals, 3, **(cur_over or {})) if gf is not None else None
                res2 = planner.plan(frame=frame, goal_specs=goals, budget=budget, policy_guide=guide2)
                tel1, tel2 = res.telemetry or {}, res2.telemetry or {}
                work_units_repeat_parity = (
                    res.status == res2.status
                    and len(res.plans) == len(res2.plans)
                    and [
                        (graph_sha256(p.proof_graph), p.operator_lineage, p.answer_exact)
                        for p in res.plans
                    ]
                    == [
                        (graph_sha256(p.proof_graph), p.operator_lineage, p.answer_exact)
                        for p in res2.plans
                    ]
                    and tel1.get("expanded_states") == tel2.get("expanded_states")
                    and tel1.get("first_plan_expanded_states") == tel2.get("first_plan_expanded_states")
                    and tel1.get("policy_calls_before_first_plan") == tel2.get("policy_calls_before_first_plan")
                    and tel1.get("policy_calls_after_first_plan") == tel2.get("policy_calls_after_first_plan")
                )

            tel = res.telemetry or {}
            per_arm_rows[arm].append(
                {
                    "case_id": cid,
                    "stratum": c["stratum"],
                    "expected_negative": expected_neg,
                    "eval_mode": eval_mode,
                    "status": status,
                    "failure_code": res.failure_code,
                    "plan_count": len(plans),
                    "answers_count": len(oracle_answers),
                    "strict_replay_passed": strict_ok,
                    "student_projection_valid": proj_valid,
                    "policy_disabled_reasons": tel.get("policy_disabled_reasons"),
                    "timeout_hit": tel.get("timeout_hit"),
                    "elapsed_ms": elapsed_ms,
                    "exception": exc_str,
                }
            )

        per_arm_summary[arm] = {
            "total_cases": len(cases),
            "positive_cases": pos_total,
            "positive_verified": pos_verified,
            "positive_verified_rate": round(pos_verified / max(1, pos_total), 4),
            "negative_cases": neg_total,
            "negative_fail_closed": neg_fail_closed,
            "negative_fail_closed_rate": round(neg_fail_closed / max(1, neg_total), 4),
            "false_acceptances": false_acceptances,
            "independent_replay_checked_plans": replay_checked,
            "independent_replay_passed_plans": replay_passed,
            "independent_replay_failures": replay_checked - replay_passed,
            "student_projection_checked_bundles": student_proj_checked,
            "student_projection_passed_bundles": student_proj_passed,
            "student_projection_leak_failures": student_proj_checked - student_proj_passed,
            "uncaught_exceptions": uncaught_exceptions,
            "work_units_repeat_parity": work_units_repeat_parity,
        }

    cand = per_arm_summary["stage_b_candidate"]
    wu = per_arm_summary["stage_b_cand_work_units"]
    safety_clean = all(
        s["false_acceptances"] == 0
        and s["independent_replay_failures"] == 0
        and s["student_projection_leak_failures"] == 0
        and s["uncaught_exceptions"] == 0
        for s in per_arm_summary.values()
    )
    cand_ok = (
        safety_clean
        and cand["positive_verified"] == cand["positive_cases"]
        and wu["positive_verified"] == wu["positive_cases"]
        and wu["work_units_repeat_parity"] is True
    )
    report = {
        "schema": "circ-fresh-adversarial-reliability-results/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_source_commit": lock_doc["locked_source_commit"],
        "corpus_ref": manifest["corpus_ref"],
        "corpus_sha256": actual_sha,
        "summary_by_arm": per_arm_summary,
        "all_safety_invariants_clean": safety_clean,
        "candidate_all_positives_verified_and_safe": cand_ok,
        "rows_by_arm": per_arm_rows,
    }
    C.assert_zero_paths(report, "FRESH_ADVERSARIAL_RELIABILITY_RESULTS")
    out_path = RUN_DIR / "cycle6" / "FRESH_ADVERSARIAL_RELIABILITY_RESULTS.json"
    C.write_json(out_path, report)
    print(f"WROTE {out_path}")
    for arm, s in per_arm_summary.items():
        print(
            f"  {arm}: pos={s['positive_verified']}/{s['positive_cases']} "
            f"neg_closed={s['negative_fail_closed']}/{s['negative_cases']} "
            f"false_acc={s['false_acceptances']} replay={s['independent_replay_passed_plans']}/{s['independent_replay_checked_plans']} "
            f"proj={s['student_projection_passed_bundles']}/{s['student_projection_checked_bundles']} "
            f"exc={s['uncaught_exceptions']} wu_repeat={s['work_units_repeat_parity']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
