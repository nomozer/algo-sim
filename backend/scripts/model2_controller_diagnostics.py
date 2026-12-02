# -*- coding: utf-8 -*-
"""Post-hoc diagnostics of the selected Model 2 controller `G_adaptive_cstar` (v3_s1, k=0, first-plan-only, stall 24).

NOT a score: the locked test3 result (`MODEL2_COMPARATIVE_EVALUATION.json`) stays as frozen. This answers the owner's
Phase 12 questions with new, separately labelled measurements:
  1. what `warmup_k = 0` actually does (is the first expansion guided?);
  2. the multi-plan p95 regression on test3 (192.44 ms M0 vs 218.19 ms G) — noise or systematic, and where it comes from;
  3. the cost on the oracle-fed product set under the REAL `/api/analyze` hook path (`plan_for_advisor_mode`,
     `SearchBudget(max_plans=3)`, shipped artifact, env controller) — the hook asks for 3 plans, not 1.
0 external calls; pure in-process planner. Writes `<run>/results/model2_controller_diagnostics.json`.
"""
from __future__ import annotations

import json
import os
import random
import statistics
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))
os.environ["ALLOW_LIVE_AI"] = "0"

import phase9_model2_research as R9  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

RUN = BACKEND.parent / "docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction"
ARTIFACT = BACKEND / "app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json"
SHA = "e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa"
REPS = 5


def pct(v: list[float], p: float) -> float:
    return R9._pct(v, p)


def k0_semantics(probs: list[dict]) -> dict:
    """Same problems with k=0 and k=1: k=1 skips scoring of the first expansion only, so calls(k=0) > calls(k=1)
    on every problem with >=1 scored expansion proves k=0 guides from the very first expansion (no M0 warm-up)."""
    rows0 = R9._eval_split_single(probs, model_path=ARTIFACT, warmup_k=0, first_plan_only=True, stall_expansions=24)
    rows1 = R9._eval_split_single(probs, model_path=ARTIFACT, warmup_k=1, first_plan_only=True, stall_expansions=24)
    more = sum(1 for a, b in zip(rows0, rows1) if a["policy_calls"] > b["policy_calls"])
    one_exp = [a for a in rows0 if a["expanded_states"] == 1]
    return {
        "problems": len(probs),
        "problems_with_more_policy_calls_at_k0_than_k1": more,
        "problems_solved_in_one_expansion": len(one_exp),
        "of_which_policy_called": sum(1 for a in one_exp if a["policy_calls"] > 0),
        "policy_calls_total_k0": sum(a["policy_calls"] for a in rows0),
        "policy_calls_total_k1": sum(a["policy_calls"] for a in rows1),
        "verdict": "K0_IS_ALWAYS_GUIDED_NO_M0_WARMUP" if more == sum(1 for a in rows0 if a["policy_calls"] > 0) else "UNEXPECTED",
    }


def multiplan_test3(probs: list[dict]) -> dict:
    arms = {"M0_optimized": None, "G_adaptive_cstar": ARTIFACT}
    reps: dict[str, list[list[dict]]] = {a: [] for a in arms}
    rng = random.Random(20261212)
    for _ in range(REPS):
        order = list(range(len(probs)))
        rng.shuffle(order)
        names = list(arms)
        rng.shuffle(names)
        for a in names:
            fpo = arms[a] is not None
            reps[a].append(R9._eval_split_single(probs, model_path=arms[a], warmup_k=0, first_plan_only=fpo,
                                                 stall_expansions=24 if fpo else None, max_plans=3, rng_order=order))
    per_rep_p95 = {a: [round(pct([r["wall_ms"] for r in rows], 95), 3) for rows in reps[a]] for a in arms}
    med = {a: [statistics.median(reps[a][k][i]["wall_ms"] for k in range(REPS)) for i in range(len(probs))] for a in arms}
    m0, g = reps["M0_optimized"][0], reps["G_adaptive_cstar"][0]
    diffs = sorted(((med["G_adaptive_cstar"][i] - med["M0_optimized"][i], i) for i in range(len(probs))), reverse=True)
    top = [{
        "problem_id": probs[i]["problem_id"], "family": probs[i]["family"], "delta_ms": round(d, 3),
        "m0_ms": round(med["M0_optimized"][i], 3), "g_ms": round(med["G_adaptive_cstar"][i], 3),
        "m0_expanded": m0[i]["expanded_states"], "g_expanded": g[i]["expanded_states"],
        "m0_plans": m0[i]["plans_count"], "g_plans": g[i]["plans_count"], "g_m0_restart": g[i]["fallback"],
    } for d, i in diffs[:10]]
    return {
        "setting": "max_plans=3, max_expanded_states=120 (as phase9 multiplan_budget_safety), 5 interleaved reps",
        "per_rep_pooled_p95_ms": per_rep_p95,
        "median_of_rep_p95_ms": {a: statistics.median(v) for a, v in per_rep_p95.items()},
        "per_problem_median_p95_ms": {a: round(pct(med[a], 95), 3) for a in arms},
        "per_problem_median_p50_ms": {a: round(pct(med[a], 50), 3) for a in arms},
        "mean_expanded_states": {a: round(statistics.fmean(r["expanded_states"] for r in reps[a][0]), 3) for a in arms},
        "problems_where_g_expands_more": sum(1 for a, b in zip(g, m0) if a["expanded_states"] > b["expanded_states"]),
        "problems_where_g_expands_less": sum(1 for a, b in zip(g, m0) if a["expanded_states"] < b["expanded_states"]),
        "g_m0_restarts": sum(1 for r in g if r["fallback"]),
        "plans_total": {a: sum(r["plans_count"] for r in reps[a][0]) for a in arms},
        "answer_mismatch": sum(1 for a, b in zip(g, m0) if a["answers"] and b["answers"] and a["answers"] != b["answers"]),
        "top10_slower_under_g": top,
    }


def product_hook_path(items: list[dict]) -> dict:
    """The exact hook call (`integration._hook_work`): plan_for_advisor_mode + SearchBudget(max_plans=3) + env."""
    env_m2 = {"AXO_MODEL2_POLICY_PATH": "app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json",
              "AXO_MODEL2_POLICY_SHA256": SHA, "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY": "1",
              "AXO_MODEL2_POLICY_STALL_EXPANSIONS": "24", "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS": "0"}
    os.environ.update(env_m2)
    dp = DynamicConstructionPlanner(mode="v2")
    out: dict[str, dict] = {}
    rows = {m: [[] for _ in items] for m in ("off", "trained_policy")}
    extra = {m: [None] * len(items) for m in rows}
    rng = random.Random(20261213)
    for _ in range(REPS):
        modes = list(rows)
        rng.shuffle(modes)
        for m in modes:
            for i, it in enumerate(items):
                t0 = time.perf_counter()
                res = P.plan_for_advisor_mode(dp, m, frame=it["frame"], goal_specs=it["goal_specs"], budget=SearchBudget(max_plans=3))
                rows[m][i].append((time.perf_counter() - t0) * 1000.0)
                extra[m][i] = res
    for m in rows:
        med = [statistics.median(v) for v in rows[m]]
        rs = extra[m]
        tel = [r.telemetry.get("model2_policy") or {} for r in rs]
        out[m] = {
            "problems": len(items),
            "solved": sum(1 for r in rs if r.status == "GOAL_VERIFIED"),
            "plans_total": sum(len(r.plans) for r in rs),
            "l0_l4_all": all(pl.verification_report.passed for r in rs for pl in r.plans),
            "p50_ms": round(pct(med, 50), 3), "p95_ms": round(pct(med, 95), 3), "mean_ms": round(statistics.fmean(med), 3),
            "policy_calls_total": sum(t.get("policy_calls", 0) for t in tel),
            "artifact_loaded_all": all(t.get("loaded") for t in tel) if m == "trained_policy" else None,
            "m0_restarts": sum(1 for t in tel if t.get("m0_restart")),
        }
    a_off = [dict(r.best_plan.answers) if r.best_plan else None for r in extra["off"]]
    a_m2 = [dict(r.best_plan.answers) if r.best_plan else None for r in extra["trained_policy"]]
    out["answer_mismatch"] = sum(1 for x, y in zip(a_off, a_m2) if x and y and x != y)
    out["lost_vs_off"] = sum(1 for x, y in zip(a_off, a_m2) if x and not y)
    out["p50_ratio"] = round(out["trained_policy"]["p50_ms"] / out["off"]["p50_ms"], 4)
    out["p95_ratio"] = round(out["trained_policy"]["p95_ms"] / out["off"]["p95_ms"], 4)
    return out


def main() -> int:
    t0 = time.perf_counter()
    test3 = R9.PIPE.load_problems(R9.OUT_ROOT, "test3")
    R9._eval_split_single(test3[:12], model_path=ARTIFACT)  # warm-up, discarded
    report = {
        "schema_version": "model2-controller-diagnostics/1",
        "evidence_class": "POST_HOC_DIAGNOSTIC_NOT_A_SCORE (test3 already exposed by the locked Phase 9 evaluation)",
        "external_ai_calls": 0,
        "artifact": {"path": str(ARTIFACT.relative_to(BACKEND)).replace("\\", "/"), "sha256": SHA},
        "k0_semantics_test3": k0_semantics(test3),
        "multiplan_test3": multiplan_test3(test3),
        "product_set_hook_path": product_hook_path(R9._load_product_set_frames()),
    }
    report["elapsed_s"] = round(time.perf_counter() - t0, 1)
    dest = RUN / "results" / "model2_controller_diagnostics.json"
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in report.items() if k != "multiplan_test3"}, ensure_ascii=False, indent=1)[:4000])
    print(json.dumps({k: v for k, v in report["multiplan_test3"].items() if k != "top10_slower_under_g"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
