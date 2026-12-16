# -*- coding: utf-8 -*-
"""Cycle 1: Exact Arithmetic Domain, Line-Plane Projection & Deep Prerequisite M0 Closure."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from dataclasses import replace
from datetime import datetime, timezone
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import evaluate_phase_f_model2_adoption as PF  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.operators import GoalSpec, execute_operator  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.prerequisites import compute_goal_relevant_pending_ids  # noqa: E402
from app.simulation.construction.state import PendingConstruction, build_initial_frame, make_initial_search_state  # noqa: E402
from app.simulation.construction.verifier import VerificationError, verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import measure as MS  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import radical as R  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"deep-compositional-planning-geometry-failure-closure", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
AGCI_SPLITS_PATH = Path(r"D:\tmp\axo-session2-advanced-construction\splits\agci_splits.json")

_PHASE_KEYS = (
    "goal_match_ms",
    "graph_compile_ms",
    "exact_verify_ms",
    "candidate_gen_ms",
    "policy_gate_ms",
    "policy_feature_ms",
    "policy_score_ms",
    "operator_exec_ms",
    "canonical_sig_ms",
    "duplicate_detect_ms",
)


def _run_items(
    planner: DynamicConstructionPlanner,
    items: list[dict[str, Any]],
    *,
    engine_name: str,
    raw_specs: dict[str, dict[str, Any]] | None = None,
    enable_profiling: bool = True,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, float]]:
    b = SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        enable_phase_profiling=enable_profiling,
        **P.SEARCH_ENGINES[engine_name],
    )
    rows: list[dict[str, Any]] = []
    phase_sums = {k: 0.0 for k in _PHASE_KEYS}
    for it in items:
        cid = it["case_id"]
        exp_pos = bool(it.get("expected_positive", it.get("is_positive", True)))
        sp = raw_specs.get(cid) if raw_specs else None
        oracle_ans = sp.get("_oracle_answers") if sp else None

        t0 = time.perf_counter()
        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b)
        wall_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        pp = res.telemetry.get("phase_profile") or {}
        for k in _PHASE_KEYS:
            phase_sums[k] += float(pp.get(k) or 0.0)

        rep = DC.verify_all_returned_plans(
            it["frame"],
            it["goal_specs"],
            res,
            oracle_answers=oracle_ans,
            check_scene3d=True,
        )
        solved_valid = res.status == "GOAL_VERIFIED" and bool(rep["all_valid"]) and rep["plans_valid"] >= 1
        rows.append(
            {
                "case_id": cid,
                "expected_positive": exp_pos,
                "status": res.status,
                "failure_code": res.failure_code,
                "solved_valid": solved_valid,
                "expanded_states": int(res.telemetry.get("expanded_states") or 0),
                "candidate_ops": int(res.telemetry.get("candidate_operators_evaluated") or 0),
                "first_plan_expanded": int(res.telemetry.get("first_plan_expanded_states") or 0)
                if res.telemetry.get("first_plan_expanded_states") is not None
                else None,
                "wall_ms": wall_ms,
                "plans_returned": rep["plans_returned"],
                "plans_replayed": rep["plans_replayed"],
                "plans_valid": rep["plans_valid"],
                "plans_failed": rep["plans_failed"],
                "failure_details": rep["failure_details"],
            }
        )
    metrics = DC.compute_unbiased_arm_metrics(rows)
    return metrics, rows, {k: round(v, 3) for k, v in phase_sums.items()}


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    planner = DynamicConstructionPlanner(mode="v2")
    splits = json.loads(AGCI_SPLITS_PATH.read_text(encoding="utf-8"))

    # ── 1. Exact Arithmetic Domain Closure ──────────────────────────────────
    radical_checks = [
        {"expr": "sqrt(702939169 / 44100)", "expected": "26513/210", "got": str(R.sqrt_rational(Fraction(702939169, 44100)))},
        {"expr": "sqrt(7 * 100003^2 / 11^2)", "expected": "100003*sqrt(7)/11", "got": str(R.sqrt_rational(Fraction(7 * 100003 * 100003, 121)))},
        {"expr": "sqrt(12 / 25)", "expected": "2*sqrt(3)/5", "got": str(R.sqrt_rational(Fraction(12, 25)))},
        {"expr": "sqrt(0)", "expected": "0", "got": str(R.sqrt_rational(0))},
    ]
    over_domain_refused = False
    try:
        R.sqrt_rational(Fraction(10**12 + 39, 1))
    except R.RadicalDomainError:
        over_domain_refused = True
    neg_refused = False
    try:
        R.sqrt_rational(Fraction(-1, 4))
    except R.RadicalDomainError:
        neg_refused = True

    h3_specs = {sp["problem_id"]: sp for sp in splits["agci_eval_rare_domain"] if sp["problem_id"].startswith("AGCI_RARE_H3_")}
    h3_items = [BG.hydrate_agci_spec(sp) for sp in h3_specs.values()]
    h3_opt_m, h3_opt_rows, _ = _run_items(planner, h3_items, engine_name="optimized", raw_specs=h3_specs)
    h3_deep_m, h3_deep_rows, _ = _run_items(planner, h3_items, engine_name="optimized-deep-prereq", raw_specs=h3_specs)

    assert over_domain_refused and neg_refused
    assert h3_opt_m["positive_solved"] == h3_opt_m["positive_total"] == 6
    assert h3_deep_m["positive_solved"] == h3_deep_m["positive_total"] == 6
    assert h3_opt_m["plans_failed_total"] == 0 and h3_deep_m["plans_failed_total"] == 0

    h3_md_lines = [
        "# Exact Arithmetic Domain Closure Report (`Cycle 1`)",
        "",
        f"- Generated UTC: `{datetime.now(timezone.utc).isoformat()}`",
        "- Target Fix: `backend/app/simulation/geometry/radical.py` (`_extract_square_parts` + `sqrt_rational`)",
        f"- `MAX_RADICAND`: `{R.MAX_RADICAND}` (preserved)",
        "",
        "## Root Cause & Fix Summary",
        "",
        "Previously `sqrt_rational(p/q)` multiplied `p * q` before extracting square factors (`radical(Fraction(1, q), p * q)`),",
        "causing exact rationals like `702939169 / 44100 = 26513^2 / 210^2` (`p * q = 30999617352900 > 10^12`) to raise `RadicalDomainError`",
        "despite having reduced radicand `1`. Factoring `p` and `q` independently into `(root, squarefree)` before forming `p_sf * q_sf`",
        "reduces all large square-scaled rationals cleanly inside the exact domain while keeping genuine square-free integers `> 10^12` fail-closed.",
        "",
        "## Exact Algebraic Verification",
        "",
        f"- `sqrt(702939169 / 44100)` -> `{radical_checks[0]['got']}`",
        f"- `sqrt(7 * 100003^2 / 11^2)` -> `{radical_checks[1]['got']}`",
        f"- `sqrt(12 / 25)` -> `{radical_checks[2]['got']}`",
        f"- `sqrt(0)` -> `{radical_checks[3]['got']}`",
        f"- Square-free `10^12 + 39` refused (`RadicalDomainError`): `{over_domain_refused}`",
        f"- Negative `-1/4` refused (`RadicalDomainError`): `{neg_refused}`",
        "",
        "## `AGCI_RARE_H3_00..05` Paired Replay Results",
        "",
        "| Case | Optimized Status | Deep-Prereq Status | Plans Valid | Expanded (Opt / Deep) |",
        "| --- | --- | --- | --- | --- |",
    ]
    h3_by_id_opt = {r["case_id"]: r for r in h3_opt_rows}
    for r_d in h3_deep_rows:
        r_o = h3_by_id_opt[r_d["case_id"]]
        h3_md_lines.append(
            f"| `{r_d['case_id']}` | `{r_o['status']}` | `{r_d['status']}` | `{r_d['plans_valid']}/{r_d['plans_returned']}` | `{r_o['expanded_states']} / {r_d['expanded_states']}` |"
        )
    (RUN_DIR / "EXACT_ARITHMETIC_DOMAIN_REPORT.md").write_text("\n".join(h3_md_lines) + "\n", encoding="utf-8")

    # ── 2. Projection Capability Closure ────────────────────────────────────
    p0 = E.Point3(Fraction(0), Fraction(0), Fraction(0))
    px = E.Point3(Fraction(1), Fraction(0), Fraction(0))
    py = E.Point3(Fraction(0), Fraction(1), Fraction(0))
    pz = E.Point3(Fraction(0), Fraction(0), Fraction(1))
    pl_z0 = E.Plane3.through(p0, px, py)

    proj_domain_results: list[dict[str, Any]] = []
    r1 = execute_operator("op.project_line_to_plane", {"line": E.Line3.through(p0, E.Point3(Fraction(2), Fraction(3), Fraction(4))), "plane": pl_z0}, {}, None)
    proj_domain_results.append({"case": "1_oblique_line_z0", "passed": r1["outputs"]["line"].direction.z == 0})
    r2 = execute_operator("op.project_line_to_plane", {"line": E.Line3.through(p0, px), "plane": pl_z0}, {}, None)
    proj_domain_results.append({"case": "2_line_in_plane", "passed": MS.sin_sq_line_plane(r2["outputs"]["line"], pl_z0) == 0})
    r3 = execute_operator("op.project_line_to_plane", {"line": E.Line3.through(E.Point3(Fraction(0), Fraction(0), Fraction(5)), E.Point3(Fraction(2), Fraction(0), Fraction(5))), "plane": pl_z0}, {}, None)
    proj_domain_results.append({"case": "3_parallel_line_above_plane", "passed": MS.distance_sq_point_plane(r3["outputs"]["line"].point, pl_z0) == 0})
    c4_ok = False
    try:
        execute_operator("op.project_line_to_plane", {"line": E.Line3.through(p0, pz), "plane": pl_z0}, {}, None)
    except VerificationError as exc:
        c4_ok = exc.code == "DEGENERATE_PERPENDICULAR_LINE_PROJECTION"
    proj_domain_results.append({"case": "4_perpendicular_line_fail_closed", "passed": c4_ok})
    g_obl = M.Metric(((Fraction(2), Fraction(1), Fraction(0)), (Fraction(1), Fraction(2), Fraction(0)), (Fraction(0), Fraction(0), Fraction(3))))
    r5 = execute_operator("op.project_line_to_plane", {"line": E.Line3.through(p0, E.Point3(Fraction(1), Fraction(2), Fraction(5))), "plane": pl_z0}, {}, g_obl)
    with M.using(g_obl):
        c5_ok = MS.sin_sq_line_plane(r5["outputs"]["line"], pl_z0) == 0
    proj_domain_results.append({"case": "5_gram_oblique_metric", "passed": c5_ok})
    g_sh = M.Metric(((Fraction(1), Fraction(0), Fraction(1)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(1), Fraction(0), Fraction(2))))
    c6_ok = False
    try:
        execute_operator("op.project_line_to_plane", {"line": E.Line3.through(p0, E.Point3(Fraction(-1), Fraction(0), Fraction(1))), "plane": pl_z0}, {}, g_sh)
    except VerificationError as exc:
        c6_ok = exc.code == "DEGENERATE_PERPENDICULAR_LINE_PROJECTION"
    proj_domain_results.append({"case": "6_gram_perpendicular_fail_closed", "passed": c6_ok})

    projl_specs = {sp["problem_id"]: sp for sp in splits["agci_eval_compositional_holdout"] if sp["problem_id"].startswith("AGCI_COMP_PROJL_")}
    projl_items = [BG.hydrate_agci_spec(sp) for sp in projl_specs.values()]
    for it in projl_items:
        it["expected_positive"] = True
    projl_arms = {}
    for eng in ("optimized", "optimized-prereq", "optimized-deep-prereq"):
        m, r, ph = _run_items(planner, projl_items, engine_name=eng, raw_specs=projl_specs)
        projl_arms[eng] = {"metrics": m, "per_case": r, "phase_profile_sum_ms": ph}
        assert m["positive_solved"] == 6 and m["plans_failed_total"] == 0

    proj_closure_report = {
        "schema_version": "dcp-projection-capability-closure/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "root_cause_fixed": "operators.py evaluate_goal_if_witnessed angle_line_plane early return on empty feet + L3 witness_object_ids preservation + p1==p2 projection guard",
        "domain_edge_checks": proj_domain_results,
        "AGCI_COMP_PROJL_results": projl_arms,
        "verdict": "PROJECTION_CAPABILITY_CLOSED_6_OF_6",
    }
    (RUN_DIR / "PROJECTION_CAPABILITY_CLOSURE.json").write_text(json.dumps(proj_closure_report, indent=2, ensure_ascii=False), encoding="utf-8")

    # ── 3. Deep Prerequisite, Full AGCI & Baseline Non-Drift ───────────────
    d9p_specs = {sp["problem_id"]: sp for sp in splits["agci_eval_deep_construction"] if sp["problem_id"].startswith("AGCI_DEEP_D9P_")}
    d9p_items = [BG.hydrate_agci_spec(sp) for sp in d9p_specs.values()]
    for it in d9p_items:
        it["expected_positive"] = True

    all_eval_raw: dict[str, dict[str, Any]] = {}
    all_eval_items: list[dict[str, Any]] = []
    for sname, arr in splits.items():
        if sname.startswith("agci_eval_") and isinstance(arr, list):
            for sp in arr:
                cid = sp["problem_id"]
                all_eval_raw[cid] = sp
                all_eval_items.append(BG.hydrate_agci_spec(sp))

    p75_items = [{**it, "expected_positive": True} for it in PF._load_p75_items()]
    s2_items = [{**it, "expected_positive": bool(it.get("is_positive", True))} for it in PF._load_s2_items()]

    # Negative lazy-pending fail-closed verification
    fr_bad_unused = replace(
        d9p_items[0]["frame"],
        case_id="DCP_TEST_CONTRADICTORY_UNUSED_PENDING",
        pending_constructions=tuple(d9p_items[0]["frame"].pending_constructions)
        + (PendingConstruction("p_bad_unused", "op.plane_through_three_points", "pl_bad_collinear", {"a": "E", "b": "E", "c": "F"}),),
    )
    bad_unused_res = planner.plan(
        frame=fr_bad_unused,
        goal_specs=d9p_items[0]["goal_specs"],
        budget=SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"]),
    )
    assert bad_unused_res.status != "GOAL_VERIFIED", "Fail-closed guard failed on contradictory unused pending!"

    summary_rows: dict[str, dict[str, Any]] = {}
    for cohort_name, items, raw_map in (
        ("AGCI_DEEP_D9P_9", d9p_items, d9p_specs),
        ("AGCI_ALL_240", all_eval_items, all_eval_raw),
        ("Prospective_75", p75_items, None),
        ("S2_48", s2_items, None),
    ):
        summary_rows[cohort_name] = {}
        for eng in ("optimized", "optimized-prereq", "optimized-deep-prereq"):
            m, _, ph = _run_items(planner, items, engine_name=eng, raw_specs=raw_map, enable_profiling=True)
            summary_rows[cohort_name][eng] = {"metrics": m, "phase_profile_sum_ms": ph}

    assert summary_rows["AGCI_DEEP_D9P_9"]["optimized-deep-prereq"]["metrics"]["positive_solved"] == 9
    assert summary_rows["AGCI_DEEP_D9P_9"]["optimized-deep-prereq"]["metrics"]["plans_failed_total"] == 0
    assert summary_rows["AGCI_ALL_240"]["optimized"]["metrics"]["positive_solved"] == 206
    assert summary_rows["AGCI_ALL_240"]["optimized-prereq"]["metrics"]["positive_solved"] == 206
    assert summary_rows["AGCI_ALL_240"]["optimized-deep-prereq"]["metrics"]["positive_solved"] == 206
    assert summary_rows["AGCI_ALL_240"]["optimized-deep-prereq"]["metrics"]["negative_refused"] == 34
    assert summary_rows["AGCI_ALL_240"]["optimized-deep-prereq"]["metrics"]["plans_failed_total"] == 0
    assert summary_rows["Prospective_75"]["optimized"]["metrics"]["positive_solved"] == 75
    assert summary_rows["S2_48"]["optimized"]["metrics"]["positive_solved"] == 34
    assert summary_rows["S2_48"]["optimized"]["metrics"]["negative_refused"] == 14

    md = [
        "# Deep Prerequisite Planning & Multi-Fix Closure Report (`Cycle 1`)",
        "",
        f"- Generated UTC: `{datetime.now(timezone.utc).isoformat()}`",
        f"- Fail-closed contradictory unused pending check under `optimized-deep-prereq`: `status={bad_unused_res.status}` (`code={bad_unused_res.failure_code}`)",
        "",
        "## Unbiased Paired Results Across Cohorts (`max_plans=3`, All-Plan Replay Enabled)",
        "",
        "| Cohort | Engine | Pos Solved | Neg Refused | Plans Valid / Failed | All-Attempt Mean Exp | All-Attempt p95 (ms) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for cname, engs in summary_rows.items():
        for eng, payload in engs.items():
            m = payload["metrics"]
            md.append(
                f"| `{cname}` | `{eng}` | `{m['positive_solved']}/{m['positive_total']}` | `{m['negative_refused']}/{m['negative_total']}` | `{m['plans_valid_total']}/{m['plans_returned_total']} (fail {m['plans_failed_total']})` | `{m['all_attempt_mean_expanded']}` | `{m['all_attempt_wall_p95_ms']}` |"
            )

    md.extend(
        [
            "",
            "## Phase Profiling Breakdown (`enable_phase_profiling=True`, Sum ms Across `AGCI_ALL_240`)",
            "",
            "| Engine | " + " | ".join(_PHASE_KEYS) + " |",
            "| --- | " + " | ".join("---" for _ in _PHASE_KEYS) + " |",
        ]
    )
    for eng in ("optimized", "optimized-prereq", "optimized-deep-prereq"):
        ph = summary_rows["AGCI_ALL_240"][eng]["phase_profile_sum_ms"]
        md.append(f"| `{eng}` | " + " | ".join(f"`{ph[k]}`" for k in _PHASE_KEYS) + " |")

    (RUN_DIR / "DEEP_PREREQUISITE_PLANNING_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print("CYCLE 1 COMPLETE:")
    for cname, engs in summary_rows.items():
        for eng, payload in engs.items():
            m = payload["metrics"]
            print(f"  {cname:16s} {eng:22s}: pos={m['positive_solved']}/{m['positive_total']} neg={m['negative_refused']}/{m['negative_total']} valid={m['plans_valid_total']}/{m['plans_returned_total']} exp={m['all_attempt_mean_expanded']} p95={m['all_attempt_wall_p95_ms']}ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
