# -*- coding: utf-8 -*-
"""1-Shot Locked 24-Case Qualification Runner & Protocol Lock Tool for SPIQ."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

RUN_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = RUN_DIR.parents[4]
BACKEND_DIR = REPO_ROOT / "backend"
CPPFV_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "construction-presentation-policy-final-validation" / "tools"
GCRPQ_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "generalized-construction-reliability-pedagogical-qualification" / "tools"
CRPF_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "construction-reasoning-pedagogical-fidelity" / "tools"
UCP_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "unified-construction-presentation-final-ss2-qualification" / "tools"
for _p in (str(BACKEND_DIR), str(CPPFV_TOOLS), str(GCRPQ_TOOLS), str(CRPF_TOOLS), str(UCP_TOOLS), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as CP  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
import gaclq_spec_validator as GSV  # noqa: E402
from app.ai.response_projection import project_envelope_for_role, project_scene3d_for_student  # noqa: E402
from app.simulation.construction import policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.educational_presentation import validate_student_presentation_output  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

SPECS_PATH = RUN_DIR / "fixtures" / "spiq_locked_24_specs.json"
PROTOCOL_PATH = RUN_DIR / "fixtures" / "spiq_locked_qualification_protocol.json"
OUT_PATH = RUN_DIR / "SEMANTIC_PRESENTATION_QUALIFICATION.json"
CPPFV_FIXTURE = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "construction-presentation-policy-final-validation" / "preregistered" / "internal_holdout_set.json"
SPCSC_FIXTURE = RUN_DIR / "fixtures" / "spcsc_internal_qualification_set.json"
GACLQ_FIXTURE = RUN_DIR / "fixtures" / "gaclq_locked_evaluation_set.json"

REFUSAL_STATUSES = {"DEGENERATE_CONSTRUCTION", "MISSING_PRECONDITION", "CONTRADICTORY_PREMISE"}

TRACKED_PRODUCT_FILES = (
    "backend/app/ai/response_projection.py",
    "backend/app/simulation/construction/educational_presentation.py",
    "backend/app/simulation/construction/presentation_adapter.py",
    "backend/app/simulation/construction/vacl/edit_bridge.py",
    "backend/app/simulation/geometry_functions/step_editor.py",
    "frontend/src/data/sample-loader.ts",
    "frontend/src/simulations/domains/geometry/scene3d-model.ts",
    "frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts",
    "frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts",
    "frontend/src/simulations/domains/geometry/scene3d-view.tsx",
    "frontend/src/state/construction-step-edits.ts",
)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _source_identity() -> dict[str, str]:
    out: dict[str, str] = {}
    for rel in TRACKED_PRODUCT_FILES:
        fp = REPO_ROOT / rel
        out[rel] = _sha256_file(fp) if fp.is_file() else "MISSING"
    return out


def _preflight_only() -> int:
    """Validate syntax, Gram SPD, capability scope, and disjointness WITHOUT calling planner."""
    specs_raw = json.loads(SPECS_PATH.read_text(encoding="utf-8"))
    cases = specs_raw["cases"]
    existing_texts: set[str] = set()
    for fx_p in (CPPFV_FIXTURE, SPCSC_FIXTURE, GACLQ_FIXTURE):
        for c in json.loads(fx_p.read_text(encoding="utf-8"))["cases"]:
            existing_texts.add(str(c.get("problem_text") or "").strip())
    for s in CR.build_22_sample_envelopes():
        existing_texts.add(str(s.get("problem_statement") or "").strip())

    failures: list[dict[str, Any]] = []
    for c in cases:
        cid = str(c.get("case_id"))
        pt = str(c.get("problem_text") or "").strip()
        if pt in existing_texts:
            failures.append({"case_id": cid, "error": "DUPLICATE_PROBLEM_TEXT_IN_EXISTING_FIXTURE"})
            continue
        existing_texts.add(pt)
        rep = GSV.validate_test_spec(c)
        if not bool(rep.valid_for_declared_outcome):
            failures.append({
                "case_id": cid,
                "capability_scope": rep.capability_scope,
                "primary_attribution": rep.primary_attribution,
                "issues": [iss.to_dict() for iss in rep.issues],
            })
    print(json.dumps({"preflight_total": len(cases), "failures": failures}, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


def _lock_protocol() -> int:
    specs_sha = _sha256_file(SPECS_PATH)
    proto = {
        "schema_version": "spiq-locked-qualification-protocol/1",
        "campaign_id": "semantic-presentation-integration-and-qualification",
        "evaluation_role": "internal_locked_qualification",
        "one_shot_rule": "Executed strictly once after Stage H diagnostics pass and product code is frozen.",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "specs_rel_path": "docs/evaluation/geometry/runs/semantic-presentation-integration-and-qualification/fixtures/spiq_locked_24_specs.json",
        "specs_sha256": specs_sha,
        "tested_source_identity": _source_identity(),
    }
    PROTOCOL_PATH.write_text(json.dumps(proto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Protocol locked: specs_sha256={specs_sha}")
    return 0


def _evaluate_cases(cases: list[dict[str, Any]]) -> dict[str, Any]:
    planner = DynamicConstructionPlanner(mode="v2")
    gf = CP.guide_factory(CP.REL98_PROFILE)
    budget = SearchBudget(**CP.BUDGET_COMMON, **P.SEARCH_ENGINES[CP.CPSEQ_ENGINE])

    rows: list[dict[str, Any]] = []
    passed = 0
    for c in cases:
        cid = str(c.get("case_id"))
        exp = str(c.get("expected_outcome"))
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
                sc = mb["plans"][0]["scene3d"]
                val = validate_student_presentation_output(sc, fr, proof_graph=pr.plans[0].proof_graph)
                stu_sc = project_scene3d_for_student(sc)
                env_stu = project_envelope_for_role({"scene3d": sc, "answers": {"q1": "hidden"}}, audience="student")
                q_vals = [
                    o.get("value")
                    for chk in (stu_sc, env_stu.get("scene3d") or {})
                    for o in (chk.get("objects") or ())
                    if o.get("type") == "quantity" and o.get("value") is not None
                ]
                ok = (
                    bool(mb["multiplan_validation"].get("valid"))
                    and bool(val.get("blocking_valid"))
                    and bool(leak.get("valid"))
                    and len(q_vals) == 0
                )
                rows.append({
                    "case_id": cid,
                    "family_bucket": c.get("family_bucket"),
                    "expected_outcome": exp,
                    "status": pr.status,
                    "plans_count": mb["plans_count"],
                    "blocking_valid": bool(val.get("blocking_valid")),
                    "spiq_layer_checks": val.get("spiq_layer_checks"),
                    "issues": val.get("issues", []),
                    "advisory_count": val.get("advisory_count", 0),
                    "student_zero_leak": bool(leak.get("valid")) and len(q_vals) == 0,
                    "passed": ok,
                })
            else:
                ok = False
                rows.append({
                    "case_id": cid,
                    "family_bucket": c.get("family_bucket"),
                    "expected_outcome": exp,
                    "status": pr.status,
                    "plans_count": len(pr.plans),
                    "passed": False,
                })
        elif exp == "FAIL_CLOSED_REFUSED":
            ok = (pr.status in REFUSAL_STATUSES) and (len(pr.plans) == 0)
            rows.append({
                "case_id": cid,
                "family_bucket": c.get("family_bucket"),
                "expected_outcome": exp,
                "status": pr.status,
                "plans_count": len(pr.plans),
                "passed": ok,
            })
        else:
            ok = (pr.status == exp) and (len(pr.plans) == 0)
            rows.append({
                "case_id": cid,
                "family_bucket": c.get("family_bucket"),
                "expected_outcome": exp,
                "status": pr.status,
                "plans_count": len(pr.plans),
                "passed": ok,
            })
        if ok:
            passed += 1
    return {
        "total": len(cases),
        "passed": passed,
        "failed": len(cases) - passed,
        "cases": rows,
    }


def _smoke_cppfv() -> int:
    cp_cases = json.loads(CPPFV_FIXTURE.read_text(encoding="utf-8"))["cases"]
    picks = [c for c in cp_cases if c["case_id"].startswith(("CPPFV_IH_01", "CPPFV_IH_06"))]
    res = _evaluate_cases(picks)
    print(json.dumps({"smoke_total": res["total"], "smoke_passed": res["passed"], "smoke_failed": res["failed"]}, ensure_ascii=False))
    return 0 if res["failed"] == 0 else 1


def _run_one_shot() -> int:
    assert PROTOCOL_PATH.is_file(), "Protocol file not locked yet (--lock-protocol first)."
    proto = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    cur_sha = _sha256_file(SPECS_PATH)
    assert proto["specs_sha256"] == cur_sha, "Specs hash mismatch against locked protocol!"
    assert proto["tested_source_identity"] == _source_identity(), "Source identity mutated after protocol lock!"
    assert not OUT_PATH.exists(), f"1-shot output already exists at {OUT_PATH}; refusing repeat run."

    specs = json.loads(SPECS_PATH.read_text(encoding="utf-8"))
    eval_res = _evaluate_cases(specs["cases"])
    report = {
        "schema_version": "spiq-locked-qualification-report/1",
        "campaign_id": "semantic-presentation-integration-and-qualification",
        "short_id": "SPIQ",
        "evaluation_role": "internal_locked_qualification",
        "not_claimed_as": "independent_h1_external_validation",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "workspace_ref": "<worktree_sfi>",
        "branch": "feat/simulation-first-integration",
        "specs_sha256": cur_sha,
        "protocol_sha256": _sha256_file(PROTOCOL_PATH),
        "tested_source_identity": proto["tested_source_identity"],
        "qualified": eval_res["failed"] == 0,
        "summary": {
            "total": eval_res["total"],
            "passed": eval_res["passed"],
            "failed": eval_res["failed"],
        },
        "cases": eval_res["cases"],
    }
    OUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    return 0 if eval_res["failed"] == 0 else 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight", action="store_true", help="Validate 24 specs syntax/disjointness only (0 planner calls).")
    mode.add_argument("--smoke-cppfv", action="store_true", help="Smoke test runner on CPPFV_IH_01 and CPPFV_IH_06 only.")
    mode.add_argument("--lock-protocol", action="store_true", help="Write & lock spiq_locked_qualification_protocol.json.")
    mode.add_argument("--run-locked", action="store_true", help="Execute 1-shot locked 24-case qualification.")
    args = p.parse_args()
    if args.preflight:
        return _preflight_only()
    if args.smoke_cppfv:
        return _smoke_cppfv()
    if args.lock_protocol:
        return _lock_protocol()
    return _run_one_shot()


if __name__ == "__main__":
    raise SystemExit(main())
