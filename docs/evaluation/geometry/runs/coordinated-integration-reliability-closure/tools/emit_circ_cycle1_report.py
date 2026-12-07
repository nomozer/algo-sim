# -*- coding: utf-8 -*-
"""Emit CIRC `M0_DOMAIN_VALIDATION_AND_RELIABILITY_REPORT.json` strictly from Cycle 1 raw evidence (no hand-set PASS)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402

CY = C.RUN_DIR / "cycle1"


def J(rel: str) -> dict:
    return json.loads((CY / rel).read_text(encoding="utf-8"))


def main() -> int:
    pre_lr, post_lr = J("line_relation_domain_probe.prefix_base_7c92106e8.json"), J("line_relation_domain_probe.postfix.json")
    pre_rb, post_rb = J("domain_robustness_sweep.prefix_base_7c92106e8.json"), J("domain_robustness_sweep.postfix.json")
    ident = J("identity/IDENTITY_COMPARISON.json")
    src = {p: C.sha256_file(C.BACKEND_DIR / "app/simulation/construction" / p) for p in ("planner.py", "operators.py", "graph.py")}
    pytest_rc = subprocess.run([sys.executable, "-m", "pytest", "tests/geometry/test_circ_line_relation_domain.py", "-q", "-p", "no:cacheprovider"],
                               cwd=str(C.BACKEND_DIR), capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [ln for ln in pytest_rc.stdout.splitlines() if ln.strip()][-1:] if pytest_rc.stdout else []
    limitations = [
        {"case_id": r["case_id"], "status": r["status"], "failure_code": r["failure_code"]}
        for r in post_rb["rows"] if r["status"] == "NO_PLAN_FOUND_WITHIN_BUDGET" and r["arm"] == "selected_rel98"
    ]
    remediated = (post_lr["all_pass"] and post_lr["uncaught_exceptions"] == 0 and pre_lr["uncaught_exceptions"] > 0
                  and post_rb["uncaught_in_planner"] == 0 and ident["only_exposure_cases_changed"] and ident["new_uncaught_total"] == 0
                  and pytest_rc.returncode == 0)
    doc = {
        "schema": "circ-m0-domain-validation-and-reliability-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "defect": {
            "id": "EXPOSURE-SBRC-1",
            "symptom": "uncaught GeometryError(MEASURE_UNDEFINED) escaped DynamicConstructionPlanner.plan for a `distance_skew_lines` goal on a non-skew line pair (SBRC Fresh-38 SB_F6_SKEW_2: parallel lines P-Q' and S-R').",
            "root_cause": {
                "file": "backend/app/simulation/construction/operators.py",
                "function": "evaluate_goal_if_witnessed (goal_kind == 'distance_skew_lines')",
                "mechanism": "measure.distance_sq_skew_lines(l1, l2) was evaluated unconditionally before any witness check; it correctly raises for non-skew lines, and the planner goal-evaluation loop only catches RadicalDomainError.",
                "why_reachable": "bridge.py lowers the general TypedFactNext `ask_distance_lines` ('khoảng cách giữa hai đường thẳng') to the planner goal `distance_skew_lines`; the Exact Kernel computes the general distance, so parallel or intersecting pairs reach the planner.",
                "ownership": "SS2 (construction planner); no shared-contract change required",
            },
        },
        "remediation": {
            "operators.py": "classify the line pair exactly first (kernel predicates skew_lines / parallel_lines). Skew: unchanged path. Distinct parallel: witness = perpendicular dropped from a point of one line onto the other (`perp_point_line_witness`), checked against measure.distance_sq_parallel_lines; evidence carries line_relation='parallel_distinct'. Intersecting / coincident: not witnessed (returns None). Never raises.",
            "planner.py::_goal_invalid_precondition": "line operands resolved exactly; zero-length operand -> DEGENERATE_COINCIDENT_POINTS; coincident lines -> DEGENERATE_CONTAINED_INFINITE_INTERSECTION; coplanar intersecting lines -> DEGENERATE_NON_SKEW_LINES (status DEGENERATE_CONSTRUCTION in v2 mode). Existing canonical codes only; same pattern as distance_planes. Also re-checked after pending constructions resolve.",
            "planner.py::_generate_candidates": "distinct parallel target lines: offer op.project_point_to_line from a point of each line onto the other; skew-only auxiliaries (common perpendicular, parallel plane) are not offered. Skew branch byte-identical in behaviour.",
            "graph.py": "learner text for the parallel case names parallel lines (skew text unchanged); no answer disclosed.",
            "not_done": ["no blanket GeometryError catch", "no new failure codes", "no shared registry / TypedFactNext / bridge change", "no Rel98 or policy artifact change"],
        },
        "candidate_source_identity_after_remediation": src,
        "evidence": {
            "line_relation_probe": {"cases": post_lr["cases"], "arms": post_lr["arms"], "prefix_uncaught": pre_lr["uncaught_exceptions"], "postfix_uncaught": post_lr["uncaught_exceptions"], "postfix_all_pass": post_lr["all_pass"],
                                    "files": ["cycle1/line_relation_domain_probe.prefix_base_7c92106e8.json", "cycle1/line_relation_domain_probe.postfix.json"]},
            "bounded_robustness_sweep": {"cases": post_rb["cases"], "arms": post_rb["arms"], "prefix_uncaught": pre_rb["uncaught_in_planner"], "postfix_uncaught": post_rb["uncaught_in_planner"],
                                         "prefix_uncaught_cases": sorted({r["case_id"] for r in pre_rb["rows"] if r.get("uncaught_in_planner")}),
                                         "postfix_status_counts": post_rb["status_counts"],
                                         "files": ["cycle1/domain_robustness_sweep.prefix_base_7c92106e8.json", "cycle1/domain_robustness_sweep.postfix.json"]},
            "behavioural_identity_on_regression_pools": {"total_case_runs": ident["total_case_runs"], "differences": ident["total_differences"],
                                                         "differing_uids": sorted({d["uid"] for a in ident["arms"].values() for d in a["differences"]}),
                                                         "only_exposure_cases_changed": ident["only_exposure_cases_changed"],
                                                         "arms": {k: {"identical": v["identical"], "cases": v["cases"]} for k, v in ident["arms"].items()},
                                                         "file": "cycle1/identity/IDENTITY_COMPARISON.json"},
            "tests": {"file": "backend/tests/geometry/test_circ_line_relation_domain.py", "returncode": pytest_rc.returncode, "summary": tail},
        },
        "observed_non_defect_limitations": {
            "description": "Typed, fail-closed outcomes found by the sweep that are capability limits, not reliability defects; left unchanged (bounded scope).",
            "cases": limitations,
        },
        "verdicts": (["EXPOSURE_SBRC_1_REMEDIATED", "M0_DOMAIN_VALIDATION_RELIABILITY_VERIFIED"] if remediated else []),
        "sbrc_scoring_changed": False,
        "note": "SB_F6_SKEW_2 remains excluded from SBRC scoring; its post-fix outcome (GOAL_VERIFIED, 33a) is supplemental CIRC evidence only.",
    }
    C.write_json(C.RUN_DIR / "M0_DOMAIN_VALIDATION_AND_RELIABILITY_REPORT.json", doc)
    print("verdicts", doc["verdicts"], "tests", tail)
    return 0 if remediated else 1


if __name__ == "__main__":
    raise SystemExit(main())
