# -*- coding: utf-8 -*-
"""Stage H Historical Diagnostics & Multi-Role Student Zero-Leak Audit for SPIQ."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Any

RUN_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = RUN_DIR.parents[4]
BACKEND_DIR = REPO_ROOT / "backend"
CPPFV_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "construction-presentation-policy-final-validation" / "tools"
CRPF_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "construction-reasoning-pedagogical-fidelity" / "tools"
GCRPQ_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "generalized-construction-reliability-pedagogical-qualification" / "tools"
UCP_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "unified-construction-presentation-final-ss2-qualification" / "tools"
SRFRA_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "scientific-research-freeze-reproducibility-audit" / "tools"
for _p in (str(BACKEND_DIR), str(CPPFV_TOOLS), str(CRPF_TOOLS), str(GCRPQ_TOOLS), str(UCP_TOOLS), str(SRFRA_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as CP  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
import srfra_common as SR  # noqa: E402
from app.ai.response_projection import (  # noqa: E402
    project_envelope_for_role,
    project_scene3d_for_student,
    project_share_snapshot_for_student,
)
from app.simulation.construction import policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.educational_presentation import (  # noqa: E402
    validate_official_sample_scene_presentation,
    validate_student_presentation_output,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

REFUSAL_STATUSES = {"DEGENERATE_CONSTRUCTION", "MISSING_PRECONDITION", "CONTRADICTORY_PREMISE"}


def _eval_case_list(cases: list[dict[str, Any]], planner: DynamicConstructionPlanner, budget: SearchBudget, gf: Any) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    passed = 0
    for c in cases:
        cid = str(c.get("case_id") or c.get("id"))
        exp = str(c.get("expected_outcome") or "GOAL_VERIFIED")
        reclassified_by = None
        poly_goals = (c.get("poly_config") or {}).get("goals") or ()
        if any(isinstance(g, dict) and g.get("goal_kind") == "dihedral_angle" for g in poly_goals) and exp != "UNSUPPORTED_OPERATOR":
            exp = "UNSUPPORTED_OPERATOR"
            reclassified_by = "GACLQ_dihedral_boundary"
        _, fr, gs, _ = CP.materialize_case(c)
        pr = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=gf())
        if exp == "GOAL_VERIFIED":
            if pr.status == "GOAL_VERIFIED" and pr.plans:
                mb = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
                sb = PA.project_student_facing_construction_bundle(mb)
                leak = PA.validate_projected_student_bundle(
                    sb,
                    target_answers=[p.answer for p in pr.plans if p.answer],
                    given_texts=(str(getattr(fr, "problem_text", "") or ""),),
                )
                first_sc = mb["plans"][0]["scene3d"]
                val = validate_student_presentation_output(first_sc, fr, proof_graph=pr.plans[0].proof_graph)
                # Verify student projection strips answer quantities while preserving angle_witness_meta when present
                had_awm = any(isinstance(s.get("angle_witness_meta"), dict) for s in (first_sc.get("formation") or {}).get("steps") or ())
                stu_sc = sb["plans"][0]["scene3d"]
                has_stu_awm = any(isinstance(s.get("angle_witness_meta"), dict) for s in (stu_sc.get("formation") or {}).get("steps") or ())
                awm_preserved = (not had_awm) or has_stu_awm
                proj_ok = bool(leak.get("valid")) and awm_preserved
                # Also exercise project_scene3d_for_student + envelope & share snapshot student projection
                direct_stu = project_scene3d_for_student(first_sc)
                env_stu = project_envelope_for_role({"scene3d": first_sc, "answers": {"q1": "secret"}}, audience="student")
                share_stu = project_share_snapshot_for_student({"scene3d": first_sc, "answers": {"q1": "secret"}})
                direct_q_vals = [
                    o.get("value")
                    for sc_check in (direct_stu, env_stu.get("scene3d") or {}, share_stu.get("scene3d") or {})
                    for o in (sc_check.get("objects") or ())
                    if o.get("type") == "quantity" and o.get("value") is not None
                ]
                ok = (
                    bool(mb["multiplan_validation"].get("valid"))
                    and bool(val.get("blocking_valid"))
                    and proj_ok
                    and len(direct_q_vals) == 0
                )
                rows.append({
                    "case_id": cid,
                    "expected": exp,
                    "status": pr.status,
                    "plans_count": mb["plans_count"],
                    "blocking_valid": bool(val.get("blocking_valid")),
                    "issues": val.get("issues", []),
                    "advisory_count": val.get("advisory_count", 0),
                    "student_zero_leak": bool(leak.get("valid")) and len(direct_q_vals) == 0,
                    "angle_witness_preserved_for_student": awm_preserved,
                    "passed": ok,
                })
            else:
                ok = False
                rows.append({"case_id": cid, "expected": exp, "status": pr.status, "plans_count": 0, "passed": False})
        elif exp == "FAIL_CLOSED_REFUSED":
            ok = (pr.status in REFUSAL_STATUSES) and (len(pr.plans) == 0)
            rows.append({"case_id": cid, "expected": exp, "status": pr.status, "plans_count": len(pr.plans), "passed": ok})
        else:
            ok = (pr.status == exp) and (len(pr.plans) == 0)
            row_u: dict[str, Any] = {"case_id": cid, "expected": exp, "status": pr.status, "plans_count": len(pr.plans), "passed": ok}
            if reclassified_by:
                row_u["reclassified_by"] = reclassified_by
            rows.append(row_u)
        if ok:
            passed += 1
    return {
        "total": len(cases),
        "passed": passed,
        "failed": len(cases) - passed,
        "cases": rows,
    }


def _eval_samples() -> dict[str, Any]:
    samples = CR.build_22_sample_envelopes()
    rows: list[dict[str, Any]] = []
    passed = 0
    for s in samples:
        sid = str(s["simulation_id"])
        sc = s["scene3d"]
        rep = validate_official_sample_scene_presentation(sc)
        stu_sc = project_scene3d_for_student(sc)
        spc = stu_sc.get("semantic_presentation_contract") or {}
        ok = (
            bool(rep.get("valid"))
            and bool(rep.get("blocking_valid", True))
            and spc.get("lifecycle_schema") == "active-windows/2"
        )
        if ok:
            passed += 1
        rows.append({
            "sample_id": sid,
            "valid": bool(rep.get("valid")),
            "blocking_valid": bool(rep.get("blocking_valid", True)),
            "lifecycle_schema": spc.get("lifecycle_schema"),
            "issues": rep.get("issues", []),
            "passed": ok,
        })
    return {"total": len(samples), "passed": passed, "failed": len(samples) - passed, "samples": rows}


def _eval_100_svpr_scenes(planner: DynamicConstructionPlanner, budget: SearchBudget, gf: Any) -> dict[str, Any]:
    pools = SR.load_regression_pools()
    candidates = [*pools["development_185"], *pools["Holdout150"]]
    rows: list[dict[str, Any]] = []
    attempted = 0
    unsolved_skipped = 0
    passed = 0
    for it in candidates:
        if len(rows) >= 100:
            break
        attempted += 1
        cid = str(it["case_id"])
        pr = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget, policy_guide=gf())
        if pr.status != "GOAL_VERIFIED" or not pr.plans:
            unsolved_skipped += 1
            continue
        mb = PA.compile_multiplan_scene3d_bundle(it["frame"], pr.plans)
        sb = PA.project_student_facing_construction_bundle(mb)
        leak = PA.validate_projected_student_bundle(
            sb,
            target_answers=[p.answer for p in pr.plans if p.answer],
            given_texts=(str(getattr(it["frame"], "problem_text", "") or ""),),
        )
        val = validate_student_presentation_output(mb["plans"][0]["scene3d"], it["frame"], proof_graph=pr.plans[0].proof_graph)
        ok = bool(mb["multiplan_validation"].get("valid")) and bool(val.get("blocking_valid")) and bool(leak.get("valid"))
        if ok:
            passed += 1
        rows.append({
            "case_id": cid,
            "multiplan_valid": bool(mb["multiplan_validation"].get("valid")),
            "blocking_valid": bool(val.get("blocking_valid")),
            "student_zero_leak": bool(leak.get("valid")),
            "issues": val.get("issues", []),
            "passed": ok,
        })
    return {
        "target_scenes": 100,
        "attempted_candidates": attempted,
        "unsolved_candidates_skipped": unsolved_skipped,
        "evaluated": len(rows),
        "passed": passed,
        "failed": len(rows) - passed,
        "failures": [r for r in rows if not r["passed"]],
    }


def main() -> int:
    planner = DynamicConstructionPlanner(mode="v2")
    gf = CP.guide_factory(CP.REL98_PROFILE)
    budget = SearchBudget(**CP.BUDGET_COMMON, **P.SEARCH_ENGINES[CP.CPSEQ_ENGINE])

    cp_cases = json.loads((REPO_ROOT / "docs/evaluation/geometry/runs/construction-presentation-policy-final-validation/preregistered/internal_holdout_set.json").read_text("utf-8"))["cases"]
    sp_cases = json.loads((RUN_DIR / "fixtures/spcsc_internal_qualification_set.json").read_text("utf-8"))["cases"]
    ga_cases = json.loads((RUN_DIR / "fixtures/gaclq_locked_evaluation_set.json").read_text("utf-8"))["cases"]

    samples_rep = _eval_samples()
    cppfv_rep = _eval_case_list(cp_cases, planner, budget, gf)
    spcsc_rep = _eval_case_list(sp_cases, planner, budget, gf)
    gaclq_rep = _eval_case_list(ga_cases, planner, budget, gf)
    svpr100_rep = _eval_100_svpr_scenes(planner, budget, gf)

    all_pass = (
        samples_rep["failed"] == 0
        and cppfv_rep["failed"] == 0
        and spcsc_rep["failed"] == 0
        and gaclq_rep["failed"] == 0
        and svpr100_rep["evaluated"] == 100
        and svpr100_rep["failed"] == 0
    )

    report = {
        "schema_version": "spiq-regression-diagnostics/1",
        "campaign_id": "semantic-presentation-integration-and-qualification",
        "evaluation_role": "regression_diagnostic",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "workspace_ref": "<worktree_sfi>",
        "branch": "feat/simulation-first-integration",
        "all_diagnostics_passed": all_pass,
        "summary": {
            "official_samples": f"{samples_rep['passed']}/{samples_rep['total']}",
            "cppfv_20": f"{cppfv_rep['passed']}/{cppfv_rep['total']}",
            "spcsc_16": f"{spcsc_rep['passed']}/{spcsc_rep['total']}",
            "gaclq_18": f"{gaclq_rep['passed']}/{gaclq_rep['total']}",
            "svpr_100_scenes": f"{svpr100_rep['passed']}/{svpr100_rep['evaluated']}",
        },
        "official_samples": samples_rep,
        "cppfv": cppfv_rep,
        "spcsc": spcsc_rep,
        "gaclq": gaclq_rep,
        "svpr_100_scenes": svpr100_rep,
    }
    out_path = RUN_DIR / "regression_diagnostic_results.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    print("all_diagnostics_passed:", all_pass)
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
