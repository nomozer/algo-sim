# -*- coding: utf-8 -*-
"""Compare CIRC identity-check outputs (pre-fix base source vs post-fix source), per arm and per case.

A case is IDENTICAL when status, failure code, plan count, first-plan expansions, plan footprints, canonical method
signatures and exact answers all match. Every difference is listed with the goal kinds involved, so a reviewer can
confirm that only `distance_skew_lines` cases on non-skew line pairs changed. Output:
`cycle1/identity/IDENTITY_COMPARISON.json`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402

KEYS = ("status", "failure_code", "plans", "first_plan_expanded", "footprints", "method_sigs", "answers")
ARMS = ("selected_rel98_det", "selected_m0", "product_v5_det", "product_m0")


def main() -> int:
    idir = C.RUN_DIR / "cycle1" / "identity"
    base_label = sys.argv[1] if len(sys.argv) > 1 else "prefix_base_7c92106e8"
    new_label = sys.argv[2] if len(sys.argv) > 2 else "postfix"
    out: dict = {"schema": "circ-identity-comparison/1", "base_label": base_label, "new_label": new_label, "compared_keys": list(KEYS), "arms": {}}
    total_cases = total_diff = 0
    for arm in ARMS:
        a = json.loads((idir / f"{base_label}__{arm}.json").read_text(encoding="utf-8"))
        b = json.loads((idir / f"{new_label}__{arm}.json").read_text(encoding="utf-8"))
        diffs, n = [], 0
        for pool, rows in a["pools"].items():
            brow = {r["uid"]: r for r in b["pools"][pool]}
            for r in rows:
                n += 1
                q = brow[r["uid"]]
                changed = [k for k in KEYS if r.get(k) != q.get(k)]
                if changed:
                    diffs.append({"uid": r["uid"], "goal_kinds": r["goal_kinds"], "changed_keys": changed,
                                  "base": {k: r.get(k) for k in ("status", "failure_code", "plans")} | {"exception": r.get("exception")},
                                  "new": {k: q.get(k) for k in ("status", "failure_code", "plans", "answers")}})
        out["arms"][arm] = {
            "cases": n,
            "identical": n - len(diffs),
            "differences": diffs,
            "all_differences_are_distance_skew_lines": all("distance_skew_lines" in d["goal_kinds"] for d in diffs),
            "base_uncaught": sum(1 for rows in a["pools"].values() for r in rows if r["status"] == "UNCAUGHT_EXCEPTION"),
            "new_uncaught": sum(1 for rows in b["pools"].values() for r in rows if r["status"] == "UNCAUGHT_EXCEPTION"),
            "base_planner_sha256": a["app_planner_sha256"],
            "new_planner_sha256": b["app_planner_sha256"],
        }
        total_cases += n
        total_diff += len(diffs)
        print(f"{arm}: {n - len(diffs)}/{n} identical; diffs={[d['uid'] for d in diffs]}")
    out["total_case_runs"] = total_cases
    out["total_differences"] = total_diff
    out["only_exposure_cases_changed"] = all(v["all_differences_are_distance_skew_lines"] for v in out["arms"].values())
    out["new_uncaught_total"] = sum(v["new_uncaught"] for v in out["arms"].values())
    C.write_json(idir / "IDENTITY_COMPARISON.json", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
