# -*- coding: utf-8 -*-
"""Model 2 controller selection + confirmatory evaluation (run `production-runtime-default-cutover`).

Protocol: docs/evaluation/geometry/runs/production-runtime-default-cutover/MODEL2_CONFIRMATORY_PREREGISTRATION.md.
Every arm runs through the PRODUCT entry `policy.plan_for_advisor_mode` with its own environment and the hook's budget
(`SearchBudget(max_plans=N)` defaults). In-process, 0 external calls. Phases:
  --phase select   : D1 dev2 + D2 oracle-fed product set, full bundle (max_plans=3)  -> results/model2_selection.json
  --phase confirm  : test4 full bundle + first plan, D2 full bundle                   -> results/model2_confirmatory.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

BACKEND = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BACKEND), str(BACKEND / "scripts")]
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

import construction_policy_pipeline as PIPE  # noqa: E402
import phase9_model2_research as R9  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

RUN = BACKEND.parent / "docs/evaluation/geometry/runs/production-runtime-default-cutover"
TEST4 = RUN / "inputs/test4.json"
TEST4_SHA = "acdb3d53a5ee0728e51b8bd0df246af8ac63a2cf58df6d229019de36397db1a6"
SHA = "e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa"
REPS = 5
M2_KEYS = ("AXO_MODEL2_POLICY_PATH", "AXO_MODEL2_POLICY_SHA256", "AXO_MODEL2_POLICY_BETA", "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY",
           "AXO_MODEL2_POLICY_STALL_EXPANSIONS", "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS", "AXO_MODEL2_POLICY_RESTART",
           "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS")
_COMMON = {"AXO_MODEL2_POLICY_PATH": "app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json",
           "AXO_MODEL2_POLICY_SHA256": SHA, "AXO_MODEL2_POLICY_BETA": "0.5", "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY": "1",
           "AXO_MODEL2_POLICY_STALL_EXPANSIONS": "24", "AXO_MODEL2_POLICY_RESTART": "1"}
ARMS: dict[str, tuple[str, dict[str, str]]] = {
    "M0": ("off", {}),
    "C161": ("trained_policy", {**_COMMON, "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS": "0", "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS": "0"}),
    "V2_k2": ("trained_policy", {**_COMMON, "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS": "2", "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS": "1"}),
    "V2_k4": ("trained_policy", {**_COMMON, "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS": "4", "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS": "1"}),
    "V2_k8": ("trained_policy", {**_COMMON, "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS": "8", "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS": "1"}),
}


def pct(v: list[float], p: float) -> float:
    s = sorted(v)
    k = (len(s) - 1) * p / 100.0
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def set_arm(arm: str) -> str:
    for k in M2_KEYS:
        os.environ.pop(k, None)
    mode, env = ARMS[arm]
    os.environ.update(env)
    os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"
    return mode


def problems_items(probs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for p in probs:
        fr, goals = PIPE.problem_to_planner_input(p)
        out.append({"id": p["problem_id"], "fingerprint": p.get("structural_fingerprint", p["problem_id"]), "family": p["family"], "frame": fr, "goal_specs": goals})
    return out


def product_items() -> list[dict[str, Any]]:
    return [{"id": it["case_id"], "fingerprint": it["fingerprint"], "family": it["source"], "frame": it["frame"], "goal_specs": it["goal_specs"]}
            for it in R9._load_product_set_frames()]


def run_one(dp: Any, mode: str, it: dict[str, Any], max_plans: int) -> tuple[float, Any]:
    t0 = time.perf_counter()
    res = P.plan_for_advisor_mode(dp, mode, frame=it["frame"], goal_specs=it["goal_specs"], budget=SearchBudget(max_plans=max_plans))
    return (time.perf_counter() - t0) * 1000.0, res


def record(res: Any) -> dict[str, Any]:
    tel = res.telemetry
    m2 = tel.get("model2_policy") or {}
    guide = tel.get("policy_guidance") or (tel.get("policy_fallback") or {}).get("guide") or {}
    oc = tel.get("operator_cache") or {}
    return {
        "status": res.status, "solved": res.status == "GOAL_VERIFIED", "plans": len(res.plans),
        "l0_l4": all(pl.verification_report.passed for pl in res.plans),
        "answers": dict(res.best_plan.answers) if res.best_plan else None,
        "plan_answers": sorted(json.dumps(dict(pl.answers), sort_keys=True) for pl in res.plans),
        "expanded": tel.get("expanded_states"), "policy_calls": int(m2.get("policy_calls") or 0),
        "policy_ms": float(guide.get("policy_ms_total") or 0.0), "m0_restart": bool(m2.get("m0_restart")),
        "loaded": m2.get("loaded"), "load_failure": m2.get("load_failure"), "memo_hits": int(oc.get("hits") or 0),
    }


def evaluate(items: list[dict[str, Any]], max_plans: int, arms: list[str], seed_base: int) -> dict[str, Any]:
    dp = DynamicConstructionPlanner(mode="v2")
    for arm in arms:  # warm-up pass, discarded
        mode = set_arm(arm)
        for it in items[:12]:
            run_one(dp, mode, it, max_plans)
    lat: dict[str, list[list[float]]] = {a: [[] for _ in items] for a in arms}
    recs: dict[str, list[dict[str, Any] | None]] = {a: [None] * len(items) for a in arms}
    nondet: dict[str, int] = defaultdict(int)
    for rep in range(REPS):
        rng = random.Random(seed_base + rep)
        order_arms = list(arms)
        rng.shuffle(order_arms)
        for arm in order_arms:
            mode = set_arm(arm)
            order = list(range(len(items)))
            rng.shuffle(order)
            for i in order:
                ms, res = run_one(dp, mode, items[i], max_plans)
                lat[arm][i].append(ms)
                r = record(res)
                prev = recs[arm][i]
                if prev is not None and (prev["status"], prev["plan_answers"], prev["expanded"]) != (r["status"], r["plan_answers"], r["expanded"]):
                    nondet[arm] += 1
                recs[arm][i] = r
    for k in M2_KEYS:
        os.environ.pop(k, None)
    med = {a: [statistics.median(v) for v in lat[a]] for a in arms}
    out: dict[str, Any] = {"problems": len(items), "max_plans": max_plans, "reps": REPS, "arms": {}}
    m0 = recs["M0"]
    for a in arms:
        rs = recs[a]
        row: dict[str, Any] = {
            "solved": sum(r["solved"] for r in rs), "plans_total": sum(r["plans"] for r in rs),
            "l0_l4_all": all(r["l0_l4"] for r in rs), "p50_ms": round(pct(med[a], 50), 3), "p95_ms": round(pct(med[a], 95), 3),
            "max_ms": round(max(med[a]), 3), "mean_ms": round(statistics.fmean(med[a]), 3),
            "mean_expanded": round(statistics.fmean(r["expanded"] or 0 for r in rs), 3),
            "policy_calls_total": sum(r["policy_calls"] for r in rs), "policy_ms_total": round(sum(r["policy_ms"] for r in rs), 3),
            "searches_with_policy_calls": sum(1 for r in rs if r["policy_calls"] > 0), "m0_restarts": sum(r["m0_restart"] for r in rs),
            "memo_hits_total": sum(r["memo_hits"] for r in rs), "nondeterministic_items": nondet.get(a, 0),
            "artifact_loaded_all": (all(r["loaded"] for r in rs) if a != "M0" else None),
            "load_failures": sorted({r["load_failure"] for r in rs if r["load_failure"]}) if a != "M0" else [],
        }
        if a != "M0":
            row["vs_M0"] = {
                "answer_mismatch": sum(1 for x, y in zip(rs, m0) if x["answers"] and y["answers"] and x["answers"] != y["answers"]),
                "lost": sum(1 for x, y in zip(rs, m0) if y["solved"] and not x["solved"]),
                "gained": sum(1 for x, y in zip(rs, m0) if x["solved"] and not y["solved"]),
                "items_with_fewer_plans": sum(1 for x, y in zip(rs, m0) if x["plans"] < y["plans"]),
                "p50_ratio": round(row["p50_ms"] / out["arms"]["M0"]["p50_ms"], 4) if "M0" in out["arms"] else None,
                "p95_ratio": round(row["p95_ms"] / out["arms"]["M0"]["p95_ms"], 4) if "M0" in out["arms"] else None,
                **bootstrap(items, med[a], med["M0"]),
            }
        out["arms"][a] = row
    out["per_item"] = [{"id": it["id"], "family": it["family"], **{a: {"ms": round(med[a][i], 3), "status": recs[a][i]["status"], "plans": recs[a][i]["plans"],
                        "expanded": recs[a][i]["expanded"], "calls": recs[a][i]["policy_calls"], "restart": recs[a][i]["m0_restart"]} for a in arms}}
                       for i, it in enumerate(items)]
    return out


def bootstrap(items: list[dict[str, Any]], arm_ms: list[float], m0_ms: list[float], n: int = 10000, seed: int = 20261128) -> dict[str, Any]:
    by: dict[str, list[int]] = defaultdict(list)
    for i, it in enumerate(items):
        by[it["fingerprint"]].append(i)
    cl = list(by.values())
    rng = random.Random(seed)
    r50, r95 = [], []
    for _ in range(n):
        idx = [i for _ in cl for i in cl[rng.randrange(len(cl))]]
        a = [arm_ms[i] for i in idx]
        m = [m0_ms[i] for i in idx]
        r50.append(pct(a, 50) / max(1e-9, pct(m, 50)))
        r95.append(pct(a, 95) / max(1e-9, pct(m, 95)))
    r50.sort(); r95.sort()
    lo, hi = int(0.025 * n), int(0.975 * n)
    return {"clusters": len(cl), "resamples": n, "p50_ratio_ci95": [round(r50[lo], 4), round(r50[hi], 4)], "p95_ratio_ci95": [round(r95[lo], 4), round(r95[hi], 4)]}


def select(d1: dict[str, Any], d2: dict[str, Any]) -> dict[str, Any]:
    elig = {}
    for a in ("V2_k2", "V2_k4", "V2_k8"):
        reasons = []
        for name, s in (("D1", d1), ("D2", d2)):
            r, m0 = s["arms"][a], s["arms"]["M0"]
            v = r["vs_M0"]
            if v["answer_mismatch"] or v["lost"] or not r["l0_l4_all"] or r["plans_total"] < m0["plans_total"]:
                reasons.append(f"{name}_SAFETY")
        if d2["arms"][a]["vs_M0"]["p50_ratio"] > 1.05 or d2["arms"][a]["vs_M0"]["p95_ratio"] > 1.05:
            reasons.append("D2_PRODUCT_NON_INFERIORITY")
        elig[a] = reasons
    ok = [a for a, rs in elig.items() if not rs]
    chosen = None
    if ok:
        best = min(d1["arms"][a]["vs_M0"]["p95_ratio"] for a in ok)
        near = [a for a in ok if d1["arms"][a]["vs_M0"]["p95_ratio"] <= best + 0.02]
        chosen = max(near, key=lambda a: int(a.split("_k")[1]))
    return {"eligibility_failures": elig, "eligible": ok, "selected": chosen,
            "rule": "eligible on D1+D2 safety and D2 p50/p95 ratio <= 1.05; min D1 full-bundle p95 ratio; within 0.02 prefer larger k"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=("select", "confirm"), required=True)
    ap.add_argument("--smoke", type=int, default=0, help="harness check on the first N dev2 items only; writes nothing")
    a = ap.parse_args()
    t0 = time.perf_counter()
    arms = list(ARMS)
    if a.smoke:
        global REPS
        REPS = 1
        s = evaluate(problems_items(PIPE.load_problems(R9.OUT_ROOT, "dev2")[: a.smoke]), 3, arms, 1)
        print(json.dumps({arm: {k: v for k, v in r.items() if k != "vs_M0"} | {"vs": {k: v for k, v in (r.get("vs_M0") or {}).items() if "ci" not in k}}
                          for arm, r in s["arms"].items()}, indent=1))
        return 0
    if a.phase == "select":
        d1 = evaluate(problems_items(PIPE.load_problems(R9.OUT_ROOT, "dev2")), 3, arms, 20261130)
        d2 = evaluate(product_items(), 3, arms, 20261140)
        rep = {"schema": "axo-model2-controller-selection/1", "evidence_class": "DEVELOPMENT_SELECTION (dev2 + exposed product set)",
               "external_ai_calls": 0, "artifact_sha256": SHA, "D1_dev2_full_bundle": d1, "D2_product_full_bundle": d2, "selection": select(d1, d2)}
        dest = RUN / "results/model2_selection.json"
    else:
        raw = TEST4.read_bytes()
        if hashlib.sha256(raw).hexdigest() != TEST4_SHA:
            raise SystemExit("test4.json does not match TEST4_LOCK.json")
        probs = json.loads(raw.decode("utf-8"))["problems"]
        t4 = problems_items(probs)
        rep = {"schema": "axo-model2-confirmatory/1", "evidence_class": "CONFIRMATORY_HOLDOUT (test4, opened once) + product set re-measure",
               "external_ai_calls": 0, "artifact_sha256": SHA, "test4_sha256": TEST4_SHA,
               "test4_full_bundle": evaluate(t4, 3, arms, 20261150),
               "test4_first_plan": evaluate(t4, 1, arms, 20261160),
               "D2_product_full_bundle": evaluate(product_items(), 3, arms, 20261170)}
        dest = RUN / "results/model2_confirmatory.json"
    rep["elapsed_s"] = round(time.perf_counter() - t0, 1)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    brief = {k: ({arm: {kk: vv for kk, vv in v2.items() if kk in ("solved", "plans_total", "p50_ms", "p95_ms", "policy_calls_total", "m0_restarts", "vs_M0")}
                     for arm, v2 in v["arms"].items()} if isinstance(v, dict) and "arms" in v else v) for k, v in rep.items()}
    print(json.dumps(brief, ensure_ascii=False, indent=1)[:12000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
