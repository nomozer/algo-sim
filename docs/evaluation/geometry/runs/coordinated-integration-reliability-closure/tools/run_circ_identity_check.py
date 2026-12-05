# -*- coding: utf-8 -*-
"""CIRC Cycle 1 — behavioural identity check of the EXPOSURE-SBRC-1 remediation (pre-fix vs post-fix source).

Runs every planner-level case of the four SBRC regression pools (CICESQ dev-185, SGCCI Holdout-150, CICESQ
Fresh-64, SBRC Fresh-38 incl. the excluded SB_F6_SKEW_2 exposure probe; TypedFactNext bridge-refusal records are
out of planner scope) on one arm and records, per case: status, failure code, plan count, first-plan expansions,
plan footprints, canonical method signatures and exact answers. Guide timing is deterministic
(max_call_ms=60000) so differences can only come from source changes.

`--app-root <dir>` imports the `app` package from an exported source tree (e.g. `git archive <base> backend/app`)
BEFORE any other import so the identical harness evaluates the pre-fix source. Output:
`cycle1/identity/<label>__<arm>.json`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import traceback
from pathlib import Path
from typing import Any

_ap = argparse.ArgumentParser()
_ap.add_argument("--arm", required=True, choices=("selected_rel98_det", "selected_m0", "product_v5_det", "product_m0"))
_ap.add_argument("--label", required=True)
_ap.add_argument("--app-root", default=None)
_ap.add_argument("--limit", type=int, default=None)
ARGS = _ap.parse_args()
if ARGS.app_root:
    sys.path.insert(0, ARGS.app_root)
    import app.simulation.construction.policy  # noqa: F401,E402  (pins `app` to the exported tree)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402

import app as _app_pkg  # noqa: E402
from app.simulation.construction.planner import _plan_footprint  # noqa: E402
from app.simulation.construction.presentation_adapter import canonical_method_signature_v2  # noqa: E402

ARM_CFG = {
    "selected_rel98_det": (C.SELECTED_ENGINE, C.SELECTED_PROFILE),
    "selected_m0": (C.SELECTED_ENGINE, None),
    "product_v5_det": (C.PRODUCT_ENGINE, C.PRODUCT_PROFILE),
    "product_m0": (C.PRODUCT_ENGINE, None),
}


def load_pools() -> dict[str, list[dict[str, Any]]]:
    return C.load_regression_pools()


def main() -> int:
    engine, prof = ARM_CFG[ARGS.arm]
    fac = C.guide_factory(prof) if prof else None
    planner = C.DynamicConstructionPlanner(mode="v2")
    pools = load_pools()
    out: dict[str, Any] = {}
    for pname, items in pools.items():
        rows = []
        for it in items[: ARGS.limit] if ARGS.limit else items:
            row: dict[str, Any] = {"uid": it["uid"], "goal_kinds": [g.goal_kind for g in it["goal_specs"]]}
            try:
                res, _ms = C.run_case(planner, it, engine=engine, guide_fac=fac, max_plans=3, guide_overrides={"max_call_ms": 60000.0} if fac else None)
                tel = res.telemetry or {}
                row.update(
                    status=res.status,
                    failure_code=res.failure_code,
                    plans=len(res.plans),
                    first_plan_expanded=tel.get("first_plan_expanded_states"),
                    footprints=[hashlib.sha256(_plan_footprint(p.proof_graph).encode()).hexdigest()[:16] for p in res.plans],
                    method_sigs=[canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in res.plans],
                    answers=[json.dumps({k: str(v) for k, v in (p.answers or {}).items()}, sort_keys=True, ensure_ascii=False) for p in res.plans],
                    exception=None,
                )
            except Exception as exc:  # pre-fix source: EXPOSURE-SBRC-1 surfaces here; recorded, never hidden
                row.update(status="UNCAUGHT_EXCEPTION", failure_code=type(exc).__name__, plans=0, first_plan_expanded=None, footprints=[], method_sigs=[], answers=[],
                           exception=f"{type(exc).__name__}: {str(exc)[:120]}", trace_tail=[ln.strip()[-140:] for ln in traceback.format_exc().splitlines()[-3:] if "File " not in ln])
            rows.append(row)
        out[pname] = rows
        print(f"[{ARGS.label}:{ARGS.arm}] {pname} n={len(rows)} verified={sum(1 for r in rows if r['status'] == 'GOAL_VERIFIED')} uncaught={sum(1 for r in rows if r['status'] == 'UNCAUGHT_EXCEPTION')}", flush=True)
    app_src = Path(_app_pkg.__file__).resolve().parent
    doc = {
        "schema": "circ-identity-check/1",
        "label": ARGS.label,
        "arm": ARGS.arm,
        "engine": engine,
        "profile": prof or "M0",
        "guide_timing": "deterministic (max_call_ms=60000)" if prof else "n/a (M0)",
        "app_source": "exported_tree" if ARGS.app_root else "worktree",
        "app_planner_sha256": C.sha256_file(app_src / "simulation/construction/planner.py"),
        "app_operators_sha256": C.sha256_file(app_src / "simulation/construction/operators.py"),
        "pools": out,
    }
    C.write_json(C.RUN_DIR / "cycle1" / "identity" / f"{ARGS.label}__{ARGS.arm}.json", doc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
