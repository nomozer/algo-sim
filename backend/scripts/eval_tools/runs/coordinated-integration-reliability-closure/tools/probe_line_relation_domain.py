# -*- coding: utf-8 -*-
"""CIRC Cycle 1 — line-relation domain probe for the `distance_skew_lines` planner goal (EXPOSURE-SBRC-1).

Runs a fixed, preregistered set of synthetic configurations (true skew, distinct parallel, intersecting,
coincident, degenerate operand, missing operand, near-boundary skew, pending-derived parallel lines and
multi-goal mixes) through M0 and the frozen Rel98 guide on both the product engine/profile and the
SBRC selected candidate. Records status/failure code/answer/plan count and asserts that no uncaught
exception escapes the planner. Output: `cycle1/line_relation_domain_probe.json`.
"""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402


def _g(l1: list[str], l2: list[str]) -> dict[str, Any]:
    return {"goal_kind": "distance_skew_lines", "operands": {"line1": l1, "line2": l2}, "length_unit": "a"}


def build_specs() -> list[dict[str, Any]]:
    R = BG._rect_prism
    pend_mn = [
        BG._pend("p_m", "op.midpoint_segment", "M", {"a": "P", "b": "Q"}),
        BG._pend("p_n", "op.midpoint_segment", "N", {"a": "S", "b": "R"}),
    ]
    rows = [
        ("CIRC_LR_ORIG_PARALLEL_PQp_SRp", R("CIRC_LR_ORIG_PARALLEL_PQp_SRp", "circ", 33, 33, 47, 0, 0, [_g(["P", "Q'"], ["S", "R'"])], "parallel"), "GOAL_VERIFIED", "33"),
        ("CIRC_LR_SKEW_PQ_SSp", R("CIRC_LR_SKEW_PQ_SSp", "circ", 33, 33, 47, 0, 0, [_g(["P", "Q"], ["S", "S'"])], "skew"), "GOAL_VERIFIED", "33"),
        ("CIRC_LR_PARALLEL_PQ_SpRp", R("CIRC_LR_PARALLEL_PQ_SpRp", "circ", 12, 5, 9, 0, 0, [_g(["P", "Q"], ["S'", "R'"])], "parallel"), "GOAL_VERIFIED", None),
        ("CIRC_LR_PARALLEL_OBLIQUE", R("CIRC_LR_PARALLEL_OBLIQUE", "circ", 6, 4, 5, 2, 1, [_g(["P", "P'"], ["R", "R'"])], "parallel"), "GOAL_VERIFIED", None),
        ("CIRC_LR_INTERSECT_VERTEX", R("CIRC_LR_INTERSECT_VERTEX", "circ", 6, 4, 5, 0, 0, [_g(["P", "Q"], ["P", "R"])], "intersecting"), "REFUSED", "DEGENERATE_NON_SKEW_LINES"),
        ("CIRC_LR_INTERSECT_DIAGONALS", R("CIRC_LR_INTERSECT_DIAGONALS", "circ", 6, 4, 5, 0, 0, [_g(["P", "R"], ["Q", "S"])], "intersecting"), "REFUSED", "DEGENERATE_NON_SKEW_LINES"),
        ("CIRC_LR_COINCIDENT", R("CIRC_LR_COINCIDENT", "circ", 6, 4, 5, 0, 0, [_g(["P", "Q"], ["Q", "P"])], "coincident"), "REFUSED", "DEGENERATE_CONTAINED_INFINITE_INTERSECTION"),
        ("CIRC_LR_DEGENERATE_OPERAND", R("CIRC_LR_DEGENERATE_OPERAND", "circ", 6, 4, 5, 0, 0, [_g(["P", "P"], ["Q", "R"])], "degenerate"), "REFUSED", "DEGENERATE_COINCIDENT_POINTS"),
        ("CIRC_LR_MISSING_OPERAND", R("CIRC_LR_MISSING_OPERAND", "circ", 6, 4, 5, 0, 0, [_g(["P", "X"], ["Q", "R"])], "missing"), "REFUSED", None),
        ("CIRC_LR_NEAR_PARALLEL_SKEW", R("CIRC_LR_NEAR_PARALLEL_SKEW", "circ", 1000, 1000, 1, 0, 0, [_g(["P", "Q'"], ["S", "R"])], "near_boundary"), "GOAL_VERIFIED", "1000"),
        ("CIRC_LR_PENDING_PARALLEL_MN_PS", R("CIRC_LR_PENDING_PARALLEL_MN_PS", "circ", 8, 6, 5, 0, 0, [_g(["M", "N"], ["P", "S"])], "pending_parallel", pending=pend_mn), "GOAL_VERIFIED", "4"),
        ("CIRC_LR_PENDING_INTERSECT_MN_QS", R("CIRC_LR_PENDING_INTERSECT_MN_QS", "circ", 8, 6, 5, 0, 0, [_g(["M", "N"], ["Q", "S"])], "pending_intersecting", pending=pend_mn), "REFUSED", "DEGENERATE_NON_SKEW_LINES"),
        ("CIRC_LR_MULTI_ONE_INVALID", R("CIRC_LR_MULTI_ONE_INVALID", "circ", 6, 4, 5, 0, 0, [{"goal_kind": "segment_length", "operands": {"a": "P", "b": "R'"}, "length_unit": "a"}, _g(["P", "Q"], ["P", "R"])], "multi_invalid"), "REFUSED", "DEGENERATE_NON_SKEW_LINES"),
        ("CIRC_LR_MULTI_PARALLEL_AND_SKEW", R("CIRC_LR_MULTI_PARALLEL_AND_SKEW", "circ", 6, 4, 5, 0, 0, [_g(["P", "Q"], ["S'", "R'"]), _g(["P", "Q"], ["S", "S'"])], "multi_valid"), "GOAL_VERIFIED", None),
    ]
    out = []
    for cid, sp, expect_status, expect in rows:
        out.append({"case_id": cid, "spec": sp, "expect_status": expect_status, "expect": expect})
    return out


ARMS = (
    ("product_m0", C.PRODUCT_ENGINE, None),
    ("product_v5_shipped", C.PRODUCT_ENGINE, C.PRODUCT_PROFILE),
    ("selected_m0", C.SELECTED_ENGINE, None),
    ("selected_rel98", C.SELECTED_ENGINE, C.SELECTED_PROFILE),
)


def run() -> dict[str, Any]:
    specs = build_specs()
    planner = C.DynamicConstructionPlanner(mode="v2")
    facs = {prof: C.guide_factory(prof) for _a, _e, prof in ARMS if prof}
    rows: list[dict[str, Any]] = []
    for item in specs:
        hyd = BG.hydrate_agci_spec(item["spec"])
        for arm, engine, prof in ARMS:
            rec: dict[str, Any] = {"case_id": item["case_id"], "arm": arm, "engine": engine, "profile": prof or "M0"}
            try:
                res, ms = C.run_case(planner, hyd, engine=engine, guide_fac=facs.get(prof) if prof else None, max_plans=3)
                plans = list(res.plans or ())
                answers = sorted({str(pl.answer) for pl in plans if getattr(pl, "answer", None) is not None})
                rec.update(
                    status=res.status,
                    failure_code=res.failure_code,
                    plan_count=len(plans),
                    answers=answers,
                    uncaught_exception=None,
                )
            except Exception as exc:  # recorded truthfully: this is exactly what EXPOSURE-SBRC-1 was
                rec.update(status="UNCAUGHT_EXCEPTION", failure_code=type(exc).__name__, plan_count=0, answers=[], uncaught_exception=f"{type(exc).__name__}: {str(exc)[:160]}", trace_tail=traceback.format_exc().splitlines()[-3:])
            if item["expect_status"] == "GOAL_VERIFIED":
                ok = rec["status"] == "GOAL_VERIFIED" and rec["plan_count"] >= 1
                if ok and item["expect"] is not None:
                    ok = any(a == item["expect"] or a.startswith(item["expect"]) for a in rec["answers"])
            else:
                ok = rec["status"] not in ("GOAL_VERIFIED", "UNCAUGHT_EXCEPTION") and rec["plan_count"] == 0
                if ok and item["expect"] is not None:
                    ok = rec["failure_code"] == item["expect"]
            rec["expect_status"] = item["expect_status"]
            rec["expect"] = item["expect"]
            rec["pass"] = bool(ok)
            rows.append(rec)
    return {
        "schema": "circ-line-relation-domain-probe/1",
        "cases": len(specs),
        "arms": [a for a, _e, _p in ARMS],
        "rows": rows,
        "all_pass": all(r["pass"] for r in rows),
        "uncaught_exceptions": sum(1 for r in rows if r["status"] == "UNCAUGHT_EXCEPTION"),
    }


if __name__ == "__main__":
    doc = run()
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else "postfix"
    doc["source_label"] = label
    out = C.RUN_DIR / "cycle1" / f"line_relation_domain_probe.{label}.json"
    for r in doc["rows"]:
        print(f"{'PASS' if r['pass'] else 'FAIL'} {r['case_id']:<36} {r['arm']:<20} {r['status']:<28} {str(r['failure_code']):<44} n={r['plan_count']} ans={r['answers']}")
    print("ALL_PASS", doc["all_pass"], "UNCAUGHT", doc["uncaught_exceptions"])
    if "--write" in sys.argv:
        C.write_json(out, doc)
