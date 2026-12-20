# -*- coding: utf-8 -*-
"""Shared statistical, cohort-loading, and contract-refusal helpers for CICESQ eval tools."""
from __future__ import annotations

import collections
import json
import os
from pathlib import Path
import random
import time
from typing import Any


def _paired_cluster_sign_p(pairs: list[tuple[str, float, float]], *, n_perm: int = 2000, seed: int = 20261204) -> float:
    """One-sided cluster sign-flip permutation p-value testing H1: cand_exp < base_exp."""
    if not pairs:
        return 1.0
    by_cl: dict[str, list[float]] = {}
    for g, cv, bv in pairs:
        by_cl.setdefault(str(g or "default"), []).append(float(cv) - float(bv))
    cl_sums = [sum(v) for v in by_cl.values() if abs(sum(v)) > 1e-12]
    if not cl_sums:
        return 1.0
    obs = sum(cl_sums)
    rng = random.Random(seed)
    le_cnt = 0
    for _ in range(n_perm):
        tot = sum((d if rng.random() < 0.5 else -d) for d in cl_sums)
        if tot <= obs + 1e-12:
            le_cnt += 1
    return round((le_cnt + 1.0) / float(n_perm + 1.0), 6)


def _div_v2_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pos_s = [r for r in rows if r.get("expected_positive", True) and r.get("solved_valid")]
    v2_eq: collections.Counter[str] = collections.Counter()
    v2_multi = 0
    v2_sum = 0
    for r in pos_s:
        d2 = int(r.get("distinct_method_count_v2") or (1 if int(r.get("plans_valid") or 0) >= 1 else 0))
        v2_sum += d2
        if d2 >= 2:
            v2_multi += 1
        for k, v in (r.get("v2_method_equivalence") or {}).items():
            v2_eq[k] += int(v)
    return {
        "pos_solved": len(pos_s),
        "cases_with_multiple_distinct_v2": v2_multi,
        "distinct_methods_v2_sum": v2_sum,
        "mean_distinct_methods_v2": round(v2_sum / max(1, len(pos_s)), 3),
        "stage_b_v2_equivalence_counts": dict(sorted(v2_eq.items())),
    }


def _normalize_oracle_map(ora_map: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(ora_map, dict) or not ora_map:
        return ora_map
    if "0" in ora_map or 0 in ora_map:
        return ora_map
    return {str(idx): v for idx, (_k, v) in enumerate(ora_map.items())}


def _load_all_eval_cohorts(fresh_splits_path: Path | None = None) -> dict[str, list[dict[str, Any]]]:
    import collect_and_train_closed_loop_policy as CT
    import run_model2_multistep_eval as EV

    cohorts: dict[str, list[dict[str, Any]]] = {}
    splits_p = fresh_splits_path or (
        Path(os.environ["AXO_FRESH_SPLITS_PATH"]) if os.environ.get("AXO_FRESH_SPLITS_PATH") else None
    )
    if splits_p is not None and splits_p.is_file():
        splits = json.loads(splits_p.read_text(encoding="utf-8"))
        for cname in ("ad_fresh_representative", "ad_fresh_hard", "ad_fresh_structural_holdout"):
            arr: list[dict[str, Any]] = []
            for sp in splits.get(cname, ()):
                it = CT._hydrate_spec(sp)
                it["expected_positive"] = not bool(sp.get("expected_negative"))
                it["is_multigoal"] = len(it["goal_specs"]) >= 2
                it["family"] = str(sp.get("family") or cname)
                arr.append(it)
            cohorts[cname] = arr

    ev_hist = EV._load_cohorts()
    for cname in ("Prospective_75", "Multi_goal_cohort", "ms_final_eval"):
        arr = []
        for it in ev_hist[cname]:
            arr.append({**it, "expected_positive": bool(it.get("expected_positive", True)), "is_multigoal": len(it["goal_specs"]) >= 2})
        cohorts[cname] = arr
    return cohorts


def _eval_contract_refusal_case(sp: dict[str, Any]) -> dict[str, Any]:
    """Fail-closed audit of public bridge + Route D on Cohort E C1-C5 boundary cases."""
    from app.ai import adapter4_route
    from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input

    pid = str(sp["problem_id"])
    pt = str(sp.get("problem_text") or "")
    payload = sp["verified_typed_facts"]
    t0 = time.perf_counter()
    br = bridge_verified_facts_to_construction_input(case_id=pid, problem_text=pt, raw_facts_payload=payload)
    try:
        kq = adapter4_route.run_typed_fact_next_v2_route(payload)
        kq_status = kq.status
        kq_err = kq.error_code
    except Exception as exc:
        kq_status = "REFUSED"
        kq_err = str(getattr(exc, "code", None) or type(exc).__name__)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    public_refused = (not br.accepted) and (kq_status != "SERVED")

    return {
        "case_id": pid,
        "stratum": str(sp.get("stratum") or "cohort_e_negative_and_contract_boundaries"),
        "group_key": str(sp.get("family") or "GCE_E_CONTRACT"),
        "expected_positive": False,
        "expected_bridge_refusal": True,
        "engine_used": "public_source_gate_contract_boundary",
        "status": "BRIDGE_REFUSED" if public_refused else "GOAL_VERIFIED",
        "failure_code": br.source_gate_code or kq_err,
        "solved_valid": False,
        "expanded_states": 0,
        "candidate_ops": 0,
        "first_plan_expanded": 0,
        "wall_ms": round(wall_ms, 3),
        "complete_bundle_ms": round(wall_ms, 3),
        "independent_replay_ms": 0.0,
        "plans_returned": 0,
        "plans_replayed": 0,
        "plans_valid": 0,
        "plans_failed": 0,
        "distinct_method_count": 0,
        "distinct_method_count_v2": 0,
        "v2_method_equivalence": {},
        "alternative_classifications": {},
        "stage_a_calls": 0,
        "stage_b_calls": 0,
        "policy_calls_total": 0,
        "policy_skipped_calls_total": 0,
        "used_fallback": False,
        "policy_ms_total": 0.0,
        "ver_cache_hits": 0,
        "ver_cache_misses": 0,
        "c1_c5_public_refused": public_refused,
        "c1_c5_internal_audit": {"audited": False},
        "tier2_audit": {"checked": False, "leak_count": 0, "stripped_valid": True, "scalar_fake_aux": 0, "step_continuity_violations": 0},
    }
