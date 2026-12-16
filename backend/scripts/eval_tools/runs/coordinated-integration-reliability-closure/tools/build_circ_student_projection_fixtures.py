# -*- coding: utf-8 -*-
"""Build deterministic Cycle 5 student HTTP output projection fixtures and tamper checks."""
from __future__ import annotations

import copy
import json
import pathlib
from pathlib import Path
import sys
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
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
)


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


def main() -> int:
    wl185, wl24 = C.load_cicesq_workloads()
    planner = DynamicConstructionPlanner()
    gf = C.guide_factory("unified_rel98_consolidated")

    # Select diverse verified cases: multi-plan volume, distance, angle, fractional/radical cases.
    picked: list[tuple[str, dict[str, Any], int]] = []
    seen_ids: set[str] = set()
    # 1. Explicit single-plan & multi-plan on P75_70_m0_regtri_vol if present, plus diverse wl24 + wl185 cases.
    for it in wl24:
        if it["case_id"] == "P75_70_m0_regtri_vol":
            picked.append(("single_plan_volume_radical", it, 1))
            picked.append(("multi_plan_volume_radical", it, 3))
            seen_ids.add(it["case_id"])
            break

    goal_buckets = {"distance": None, "angle": None, "volume": None, "other": None}
    for it in (*wl24, *wl185):
        if it["case_id"] in seen_ids:
            continue
        res, _ = C.run_case(planner, it, engine="optimized-s2-deep-prereq-certified", guide_fac=gf, max_plans=3)
        if res.status != "GOAL_VERIFIED" or len(res.plans) < 2:
            continue
        gkind = it["goal_specs"][0].goal_kind if it.get("goal_specs") else "other"
        bucket = "distance" if "dist" in gkind else ("angle" if "angle" in gkind else ("volume" if "vol" in gkind else "other"))
        if goal_buckets[bucket] is None:
            goal_buckets[bucket] = it
            seen_ids.add(it["case_id"])
            picked.append((f"multi_plan_{bucket}", it, 3))
        if len(picked) >= 6:
            break

    positive_fixtures: list[dict[str, Any]] = []
    base_for_tamper: tuple[dict[str, Any], dict[str, Any], list[str], tuple[str, ...]] | None = None

    for fx_name, it, mp in picked:
        res, _ = C.run_case(planner, it, engine="optimized-s2-deep-prereq-certified", guide_fac=gf, max_plans=mp)
        assert res.status == "GOAL_VERIFIED" and res.plans, f"Expected GOAL_VERIFIED for {it['case_id']}"
        raw_bundle = compile_multiplan_scene3d_bundle(it["frame"], res.plans)
        oracle_answers = _extract_oracle_answers(raw_bundle)
        assert oracle_answers, f"Expected non-empty oracle answer before projection for {it['case_id']}"
        student_bundle = project_student_facing_construction_bundle(raw_bundle)
        audit = validate_projected_student_bundle(
            student_bundle,
            target_answers=oracle_answers,
            given_texts=(it["problem_text"],),
        )
        assert audit["valid"] is True, f"Positive fixture {fx_name} failed audit: {audit}"
        assert student_bundle["student_projection_version"] == "student-construction-bundle/1"
        assert student_bundle["audience"] == "student"
        if len(res.plans) >= 2:
            assert student_bundle["multiplan_validation"]["answer_parity_verified"] is True

        raw_bytes = len(json.dumps(raw_bundle, ensure_ascii=False).encode("utf-8"))
        student_bytes = len(json.dumps(student_bundle, ensure_ascii=False).encode("utf-8"))
        positive_fixtures.append(
            {
                "fixture_id": fx_name,
                "case_id": it["case_id"],
                "max_plans": mp,
                "problem_text": it["problem_text"],
                "goal_kind": it["goal_specs"][0].goal_kind if it.get("goal_specs") else None,
                "internal_oracle_answers_count": len(oracle_answers),
                "raw_bundle_had_prohibited_answer_keys": True,
                "raw_bundle_bytes": raw_bytes,
                "student_bundle_bytes": student_bytes,
                "student_bundle": student_bundle,
                "projection_audit": audit,
            }
        )
        if base_for_tamper is None and oracle_answers:
            base_for_tamper = (it, student_bundle, oracle_answers, (it["problem_text"],))

    assert base_for_tamper is not None
    t_item, t_bundle, t_oracle, t_givens = base_for_tamper

    # Negative tampered fixture 1: explicit prohibited answer key injected.
    tamper_key = copy.deepcopy(t_bundle)
    tamper_key["plans"][0]["answer"] = t_oracle[0]
    audit_key = validate_projected_student_bundle(tamper_key, target_answers=t_oracle, given_texts=t_givens)
    assert audit_key["valid"] is False and audit_key["prohibited_keys_found"], audit_key

    # Negative tampered fixture 2: exact computed target token embedded into student-visible learner text.
    tamper_text = copy.deepcopy(t_bundle)
    steps = tamper_text["plans"][0]["presentation_step_graph"]["steps"]
    steps[0]["learner_text"] = f"{steps[0].get('learner_text', '')} (Ket qua: {t_oracle[0]})"
    audit_text = validate_projected_student_bundle(tamper_text, target_answers=t_oracle, given_texts=t_givens)
    assert audit_text["valid"] is False and audit_text["leakage_violations"], audit_text

    doc = {
        "schema": "circ-student-http-projection-fixtures/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "campaign": "coordinated-integration-reliability-closure",
        "projection_schema_version": "student-construction-bundle/1",
        "positive_fixtures_count": len(positive_fixtures),
        "all_positive_fixtures_valid": all(x["projection_audit"]["valid"] for x in positive_fixtures),
        "positive_fixtures": positive_fixtures,
        "negative_tamper_checks": [
            {
                "tamper_id": "inject_prohibited_answer_key",
                "case_id": t_item["case_id"],
                "expected_valid": False,
                "audit": audit_key,
            },
            {
                "tamper_id": "inject_target_answer_token_in_learner_text",
                "case_id": t_item["case_id"],
                "expected_valid": False,
                "audit": audit_text,
            },
        ],
    }
    C.assert_zero_paths(doc, "student_http_projection_fixtures")
    out_path = RUN_DIR / "cycle5" / "fixtures" / "student_http_projection_fixtures.json"
    C.write_json(out_path, doc)
    print(f"WROTE {out_path} (positives={len(positive_fixtures)}, negative_tamper_caught=2/2)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
