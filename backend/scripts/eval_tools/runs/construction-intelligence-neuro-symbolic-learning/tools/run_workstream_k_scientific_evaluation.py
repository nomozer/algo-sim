# -*- coding: utf-8 -*-
"""Workstreams K & O: Paired Scientific Evaluation, K5 Generalization Slices, A1-A8 Ablations, Bootstrap/Wilcoxon Stats & Runtime Benchmark."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cinsl_common as CC  # noqa: E402


def _percentile(vals: list[float], q: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
    return round(float(s[idx]), 4)


def _exact_sign_test_p(diffs: list[float]) -> float:
    nz = [d for d in diffs if abs(d) > 1e-12]
    n = len(nz)
    if n == 0:
        return 1.0
    pos = sum(1 for d in nz if d < 0)  # < 0 means challenger took FEWER expansions/ms than baseline
    k = min(pos, n - pos)
    if n <= 1000:
        p = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n) * 2.0
        return float(f"{min(1.0, p):.6g}")
    z = abs(pos - 0.5 * n) / math.sqrt(0.25 * n)
    p = math.erfc(z / math.sqrt(2.0))
    return float(f"{min(1.0, p):.6g}")


def _wilcoxon_p(diffs: list[float]) -> float:
    nz = [d for d in diffs if abs(d) > 1e-12]
    n = len(nz)
    if n < 5:
        return _exact_sign_test_p(diffs)
    ranked = sorted(((abs(d), 1 if d > 0 else -1) for d in nz), key=lambda x: x[0])
    w_pos = 0.0
    i = 0
    while i < n:
        j = i + 1
        while j < n and abs(ranked[j][0] - ranked[i][0]) <= 1e-12:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        for t in range(i, j):
            if ranked[t][1] > 0:
                w_pos += avg_rank
        i = j
    mu = n * (n + 1) / 4.0
    sigma = math.sqrt(n * (n + 1) * (2 * n + 1) / 24.0)
    if sigma <= 0:
        return 1.0
    z = (abs(w_pos - mu) - 0.5) / sigma
    p = math.erfc(max(0.0, z) / math.sqrt(2.0))
    return float(f"{min(1.0, p):.6g}")


def _paired_bootstrap_ci(diffs: list[float], *, n_boot: int = 2000, seed: int = 20261207) -> dict[str, Any]:
    if not diffs:
        return {"n": 0, "mean_diff": 0.0, "ci95": [0.0, 0.0], "sign_p": 1.0, "wilcoxon_p": 1.0}
    n = len(diffs)
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(n_boot):
        s = sum(diffs[rng.randrange(n)] for _ in range(n))
        means.append(s / float(n))
    means.sort()
    lo = means[int(0.025 * (n_boot - 1))]
    hi = means[int(0.975 * (n_boot - 1))]
    return {
        "n": n,
        "mean_diff": round(sum(diffs) / float(n), 4),
        "ci95": [round(lo, 4), round(hi, 4)],
        "wins_better": sum(1 for d in diffs if d < -1e-12),
        "ties": sum(1 for d in diffs if abs(d) <= 1e-12),
        "losses_worse": sum(1 for d in diffs if d > 1e-12),
        "sign_p": _exact_sign_test_p(diffs),
        "wilcoxon_p": _wilcoxon_p(diffs),
    }


class MaskedPolicyWrapper:
    """Feature-ablation wrapper zeroing selected 98D feature prefixes on-the-fly during PolicyGuide scoring."""

    def __init__(self, base_policy: Any, mask_prefixes: tuple[str, ...]) -> None:
        self._base = base_policy
        self.artifact = base_policy.artifact
        self.model_id = base_policy.model_id
        self._fast_hidden = getattr(base_policy, "_fast_hidden", 16)
        self._is_v2 = getattr(base_policy, "_is_v2", False)
        self._is_v3 = getattr(base_policy, "_is_v3", False)
        self._is_v4 = getattr(base_policy, "_is_v4", False)
        self._is_v5 = getattr(base_policy, "_is_v5", True)
        self._is_v6 = getattr(base_policy, "_is_v6", False)
        self._is_v2_or_v3 = getattr(base_policy, "_is_v2_or_v3", True)
        self._expected_dim = getattr(base_policy, "_expected_dim", 98)
        self._full_schema_dim = getattr(base_policy, "_full_schema_dim", 161)
        self._v2_cols = getattr(base_policy, "_v2_cols", ())
        self._lin_w = getattr(base_policy, "_lin_w", [])
        self._lin_b = getattr(base_policy, "_lin_b", 0.0)
        self._v2_full_lin_w = getattr(base_policy, "_v2_full_lin_w", [])
        fnames = list(self.artifact["feature_names"])
        self._zero_idx = {i for i, nm in enumerate(fnames) if nm.startswith(mask_prefixes)}
        # Map full 161 indices too if full 161D batch passed
        self._full_zero_idx = {CC.POL.V5_FEATURE_INDEX[fnames[i]] for i in self._zero_idx if fnames[i] in CC.POL.V5_FEATURE_INDEX}

    def score(self, feats: list[list[float]]) -> list[float]:
        masked: list[list[float]] = []
        for f in feats:
            lf = len(f)
            z = self._full_zero_idx if lf == self._full_schema_dim else self._zero_idx
            masked.append([0.0 if idx in z else val for idx, val in enumerate(f)])
        return self._base.score(masked)

    def score_candidates(self, *args: Any, **kwargs: Any) -> list[float]:
        # Delegate to candidate_features_v5_batch and self.score
        feats = CC.POL.candidate_features_v5_batch(
            args[0], args[1], args[2], args[3], args[4],
            state_heuristic=kwargs["state_heuristic"],
            goal_op_cache=kwargs.get("goal_op_cache"),
            n_siblings=kwargs.get("n_siblings"),
            active_cols=self._v2_cols,
            stage_ctx=kwargs.get("stage_ctx"),
        )
        return self.score(feats)


def _classify_k5_slices(item: dict[str, Any]) -> list[str]:
    slices: list[str] = []
    gs = item["goal_specs"]
    fr = item["frame"]
    if fr is None:
        return ["refused_or_unbuilt"]
    gks = [g.goal_kind for g in gs]
    if len(gs) >= 2:
        slices.append("multi_goal")
    else:
        slices.append("single_goal")
    if any("sphere" in k or "curved" in k for k in gks):
        slices.append("sphere_and_curved")
    if len(fr.pending_constructions) >= 1:
        slices.append("pending_construction")
    is_nonorth = fr.chart_metric_strs != (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    slices.append("nonorthogonal_metric" if is_nonorth else "orthonormal_metric")
    if any(k in ("distance_skew_lines", "distance_planes", "section_area", "construct_section", "angle_plane_plane") for k in gks):
        slices.append("multi_step_compositional")
    return slices


def _run_arm_on_cohorts(
    arm_name: str,
    engine_name: str,
    guide_factory_fn: Any,
    cohorts: dict[str, list[dict[str, Any]]],
    *,
    budget_overrides: dict[str, Any] | None = None,
    check_pres_and_leak: bool = True,
) -> dict[str, Any]:
    pl = CC.DynamicConstructionPlanner(mode="v2")
    eng_cfg = dict(CC.POL.SEARCH_ENGINES[engine_name])
    base_b = dict(CC.CPPFV.BUDGET_COMMON)
    if budget_overrides:
        for k, v in budget_overrides.items():
            if k in base_b:
                base_b[k] = v
            else:
                eng_cfg[k] = v
    bd = CC.SearchBudget(**base_b, **eng_cfg)

    per_cohort_summary: dict[str, Any] = {}
    per_case_rows: dict[str, dict[str, Any]] = {}
    k5_bins: dict[str, list[dict[str, Any]]] = {}

    for cname, items in cohorts.items():
        pos_tot = pos_sol = neg_tot = neg_ref = multi = l0_l4_ok = leak_clean = crit0 = maj0 = 0
        fp_exps: list[float] = []
        tot_exps: list[float] = []
        ms_vals: list[float] = []
        pol_calls: list[int] = []
        fb_count = 0

        for it in items:
            cid = str(it["case_id"])
            is_pos = bool(it.get("expected_positive", True))
            fr = it.get("frame")
            gs = it.get("goal_specs") or ()

            if fr is None:
                if not is_pos:
                    neg_tot += 1
                    neg_ref += 1
                else:
                    pos_tot += 1
                continue

            guide = guide_factory_fn() if guide_factory_fn is not None else None
            t0 = time.perf_counter()
            if guide is not None:
                res = CC.POL.plan_with_policy_fallback(pl, policy_guide=guide, frame=fr, goal_specs=gs, budget=bd)
            else:
                res = pl.plan(frame=fr, goal_specs=gs, budget=bd)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            solved = res.status in ("GOAL_VERIFIED", "BEST_FOUND_UNDER_DEFINED_BUDGET") and bool(res.plans)
            exp = int(res.telemetry.get("expanded_states") or 0)
            fp_exp = int(res.telemetry.get("first_plan_expanded_states") or exp)
            m2 = res.telemetry.get("model2_policy") or {}
            pc = int(m2.get("policy_calls") or 0)
            if "policy_fallback" in res.telemetry or m2.get("switch_or_fallback") == "SWITCH_TO_M0_ON_STALL":
                fb_count += 1

            ok_l4 = False
            ok_leak = True
            ok_c0 = True
            ok_m0 = True
            if solved and res.best_plan is not None:
                ok_l4 = bool(res.best_plan.verification_report.passed)
                if check_pres_and_leak and cname in ("Fresh56", "Prospective_75", "CPPFV_20", "SPCSC_16", "GACLQ_18"):
                    pg = res.best_plan.proof_graph
                    pres = res.best_plan.presentation_graph
                    sc = CC.PA.compile_proof_graph_to_scene3d(fr, pg, pres)
                    pv = CC.EP.validate_student_presentation_output(sc, fr, pg)
                    cc = sum(1 for iss in (pv.get("issues") or ()) if str(CC.EP.classify_presentation_issue_severity(str(iss.get("code") or ""))).upper() == "CRITICAL")
                    cm = sum(1 for iss in (pv.get("issues") or ()) if str(CC.EP.classify_presentation_issue_severity(str(iss.get("code") or ""))).upper() == "MAJOR")
                    ok_c0 = cc == 0
                    ok_m0 = cm == 0
                    ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in pg.nodes if gn.node_type == "GOAL" and gn.geometry_context.get("answer") is not None)
                    lk = CC.PA.validate_student_facing_no_answer_leakage(pg, pres, sc, target_answers=ans_toks, given_texts=(fr.problem_text,))
                    ok_leak = int(lk.get("issue_count", 0)) == 0

            if is_pos:
                pos_tot += 1
                if solved:
                    pos_sol += 1
                    fp_exps.append(float(fp_exp))
                    tot_exps.append(float(exp))
                    ms_vals.append(dt_ms)
                    pol_calls.append(pc)
                    if len(res.plans) >= 2:
                        multi += 1
                    if ok_l4:
                        l0_l4_ok += 1
                    if ok_leak:
                        leak_clean += 1
                    if ok_c0:
                        crit0 += 1
                    if ok_m0:
                        maj0 += 1
            else:
                neg_tot += 1
                if not solved:
                    neg_ref += 1

            rec = {
                "case_id": f"{cname}::{cid}",
                "cohort": cname,
                "expected_positive": is_pos,
                "solved": solved,
                "fp_exp": fp_exp,
                "tot_exp": exp,
                "plans_count": len(res.plans),
                "ms": round(dt_ms, 3),
                "l0_l4_ok": ok_l4,
                "answer": res.best_plan.answer if res.best_plan else None,
            }
            per_case_rows[rec["case_id"]] = rec
            if is_pos:
                for sl in _classify_k5_slices(it):
                    k5_bins.setdefault(sl, []).append(rec)

        per_cohort_summary[cname] = {
            "pos_total": pos_tot,
            "pos_solved": pos_sol,
            "solve_rate": round(pos_sol / max(1, pos_tot), 5),
            "neg_total": neg_tot,
            "neg_refused": neg_ref,
            "refusal_rate": round(neg_ref / max(1, neg_tot), 5) if neg_tot else 1.0,
            "l0_l4_pass_rate": round(l0_l4_ok / max(1, pos_sol), 5) if pos_sol else 0.0,
            "student_zero_leak_rate": round(leak_clean / max(1, pos_sol), 5) if pos_sol else 0.0,
            "pres_critical_zero_rate": round(crit0 / max(1, pos_sol), 5) if pos_sol else 0.0,
            "pres_major_zero_rate": round(maj0 / max(1, pos_sol), 5) if pos_sol else 0.0,
            "multiplan_ge2_count": multi,
            "multiplan_ge2_rate": round(multi / max(1, pos_sol), 5) if pos_sol else 0.0,
            "mean_first_plan_exp": round(statistics.mean(fp_exps), 3) if fp_exps else 0.0,
            "median_first_plan_exp": float(statistics.median(fp_exps)) if fp_exps else 0.0,
            "mean_total_exp": round(statistics.mean(tot_exps), 3) if tot_exps else 0.0,
            "p95_total_exp": _percentile(tot_exps, 0.95),
            "mean_wall_ms": round(statistics.mean(ms_vals), 3) if ms_vals else 0.0,
            "p95_wall_ms": _percentile(ms_vals, 0.95),
            "mean_policy_calls": round(statistics.mean(pol_calls), 2) if pol_calls else 0.0,
            "fallback_count": fb_count,
        }

    k5_summary = {
        sl: {
            "total": len(arr),
            "solved": sum(1 for r in arr if r["solved"]),
            "multiplan_ge2": sum(1 for r in arr if r["plans_count"] >= 2),
            "mean_fp_exp": round(statistics.mean([r["fp_exp"] for r in arr if r["solved"]]), 3) if any(r["solved"] for r in arr) else 0.0,
            "mean_tot_exp": round(statistics.mean([r["tot_exp"] for r in arr if r["solved"]]), 3) if any(r["solved"] for r in arr) else 0.0,
        }
        for sl, arr in sorted(k5_bins.items())
    }
    return {
        "arm": arm_name,
        "engine": engine_name,
        "cohorts": per_cohort_summary,
        "k5_slices": k5_summary,
        "cases": per_case_rows,
    }


def _paired_comparison(base_cases: dict[str, Any], chal_cases: dict[str, Any]) -> dict[str, Any]:
    fp_diffs: list[float] = []
    tot_diffs: list[float] = []
    ms_diffs: list[float] = []
    parity_ok = parity_tot = 0
    for k, rb in base_cases.items():
        rc = chal_cases.get(k)
        if not rc or not rb["expected_positive"]:
            continue
        if rb["solved"] and rc["solved"]:
            parity_tot += 1
            if rb["answer"] == rc["answer"]:
                parity_ok += 1
            fp_diffs.append(float(rc["fp_exp"] - rb["fp_exp"]))
            tot_diffs.append(float(rc["tot_exp"] - rb["tot_exp"]))
            ms_diffs.append(float(rc["ms"] - rb["ms"]))
    return {
        "jointly_solved": parity_tot,
        "answer_parity_matches": parity_ok,
        "first_plan_exp_delta": _paired_bootstrap_ci(fp_diffs),
        "total_exp_delta": _paired_bootstrap_ci(tot_diffs),
        "wall_ms_delta": _paired_bootstrap_ci(ms_diffs),
    }


def _run_workstream_o_benchmark(p75: list[dict[str, Any]], neural_path: Path, neural_sha: str) -> dict[str, Any]:
    pl = CC.DynamicConstructionPlanner(mode="v2")
    bd = CC.SearchBudget(**CC.CPPFV.BUDGET_COMMON, **CC.POL.SEARCH_ENGINES["optimized-s2-cinsl-symbolic"])
    sample = p75[:25]

    CC.POL._VERIFIED_POLICIES.clear()
    t0 = time.perf_counter()
    pol_nn = CC.POL.load_policy_artifact(neural_path, expected_sha256=neural_sha)
    cold_load_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    t1 = time.perf_counter()
    _ = CC.POL._load_pinned_policy(str(neural_path), neural_sha)
    warm_load_ms = round((time.perf_counter() - t1) * 1000.0, 4)

    rss_before = CC.CPSEQ.process_memory_kib()
    latencies: dict[str, list[float]] = {"Current_M0": [], "Rel98_Linear": [], "Neural_Candidate": []}
    gf_lin = CC.CPPFV.guide_factory(CC.CPPFV.REL98_PROFILE)
    gf_nn = CC.CPPFV.guide_factory("rel98_neural_candidate")
    for it in sample:
        for nm, gf in (("Current_M0", None), ("Rel98_Linear", gf_lin), ("Neural_Candidate", gf_nn)):
            ts = time.perf_counter()
            if gf is None:
                _ = pl.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd)
            else:
                _ = CC.POL.plan_with_policy_fallback(pl, policy_guide=gf(), frame=it["frame"], goal_specs=it["goal_specs"], budget=bd)
            latencies[nm].append((time.perf_counter() - ts) * 1000.0)
    rss_after = CC.CPSEQ.process_memory_kib()

    # 8-thread concurrent worker stress test under structural guard
    conc_target = sample[:8]
    ref_out = [pl.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=gf_nn()).best_plan.answer for it in conc_target]

    def _worker(it: dict[str, Any]) -> str | None:
        r = CC.DynamicConstructionPlanner(mode="v2").plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=gf_nn())
        return r.best_plan.answer if r.best_plan else None

    t_conc = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as ex:
        conc_out = list(ex.map(_worker, conc_target))
    conc_ms = round((time.perf_counter() - t_conc) * 1000.0, 2)

    disk_free_gib = CC.CPPFV.free_disk_gib(CC.MAIN_REPO_ROOT)
    work_mib = CC.CPPFV.dir_size_mib(CC.CINSL_WORK_ROOT)
    return {
        "schema_version": "cinsl-runtime-footprint-benchmark/1",
        "campaign_id": CC.RUN_ID,
        "cold_load_ms": cold_load_ms,
        "warm_load_ms": warm_load_ms,
        "latency_ms_25_sample": {
            nm: {
                "p50_ms": _percentile(vs, 0.50),
                "p95_ms": _percentile(vs, 0.95),
                "p99_ms": _percentile(vs, 0.99),
                "mean_ms": round(statistics.mean(vs), 3),
            }
            for nm, vs in latencies.items()
        },
        "process_memory_before_kib": rss_before,
        "process_memory_after_kib": rss_after,
        "concurrent_8_workers": {
            "cases": len(conc_target),
            "exact_answer_match_vs_sequential": conc_out == ref_out,
            "wall_ms": conc_ms,
        },
        "footprint": {
            "neural_candidate_json_bytes": neural_path.stat().st_size,
            "rel98_linear_json_bytes": (CC.BACKEND_DIR / CC.POL.UNIFIED_REL98_MODEL2_POLICY_PATH).stat().st_size,
            "v5_shipped_json_bytes": (CC.BACKEND_DIR / CC.POL.DEFAULT_MODEL2_POLICY_PATH).stat().st_size,
            "cinsl_working_dir_mib": work_mib,
            "repo_drive_free_gib": disk_free_gib,
        },
    }


def main() -> None:
    dirs = CC.ensure_dirs()
    train_rcpt = json.loads((dirs["artifacts"] / "TRAINING_MANIFEST_AND_RECEIPTS.json").read_text(encoding="utf-8"))
    neural_rel = train_rcpt["selected_candidate"]["artifact_rel_path"]
    neural_sha = train_rcpt["selected_candidate"]["artifact_sha256"]
    neural_path = CC.BACKEND_DIR / neural_rel
    pol_nn = CC.POL.load_policy_artifact(neural_path, expected_sha256=neural_sha)

    pools = CC.SRFRA.load_regression_pools()
    f56 = CC.load_fresh56()
    f64 = list(pools["Fresh64"])
    for r in f64:
        r.setdefault("expected_positive", True)
        r.setdefault("cohort", "Fresh64")
    h150 = list(pools["Holdout150"])
    for r in h150:
        r.setdefault("expected_positive", True)
        r.setdefault("cohort", "Holdout150")
    p75 = CC.load_prospective_75()
    cppfv = CC.load_blind_cohort(CC.CPPFV_IH_PATH, "CPPFV_20")
    spcsc = CC.load_blind_cohort(CC.SPCSC_IQ_PATH, "SPCSC_16")
    gaclq = CC.load_blind_cohort(CC.GACLQ_EVAL_PATH, "GACLQ_18")

    all_cohorts = {
        "Fresh56": f56,
        "Fresh64_supported58": f64,
        "Holdout_150": h150,
        "Prospective_75": p75,
        "CPPFV_20": cppfv,
        "SPCSC_16": spcsc,
        "GACLQ_18": gaclq,
    }

    # 1. Lock Scientific Evaluation Protocol BEFORE running any arm
    protocol = {
        "schema_version": "cinsl-scientific-evaluation-protocol/1",
        "campaign_id": CC.RUN_ID,
        "locked_before_execution": True,
        "budget_common": CC.CPPFV.BUDGET_COMMON,
        "cohorts": {k: len(v) for k, v in all_cohorts.items()},
        "primary_arms": [
            "Historical_M0",
            "CPSEQ_M0",
            "Current_M0",
            "V5_MLP86",
            "Rel98_Linear",
            "Neural_Candidate_Rel98",
        ],
        "ablations_A1_A8": [
            "A1_NoStatePredicates",
            "A2_NoGroupG6",
            "A3_NoGroupG2G3",
            "A4_UCS_NoHeuristic",
            "A5_NoOpCache",
            "A6_HardSinglePlan",
            "A7_NoDirectWitnessCut",
            "A8_NoMethodNovelty",
        ],
        "statistical_tests": ["paired_bootstrap_2000_ci95", "exact_binomial_sign_test", "wilcoxon_signed_rank"],
    }
    CC.write_json_clean(dirs["manifests"] / "SCIENTIFIC_EVALUATION_PROTOCOL.json", protocol)

    # 2. Run all 6 primary arms across all 7 cohorts
    arm_specs = [
        ("Historical_M0", "optimized", None),
        ("CPSEQ_M0", "optimized-s2-cpseq", None),
        ("Current_M0", "optimized-s2-cinsl-symbolic", None),
        ("V5_MLP86", "optimized", CC.CPPFV.guide_factory("v5_shipped")),
        ("Rel98_Linear", "optimized-s2-cinsl-symbolic", CC.CPPFV.guide_factory(CC.CPPFV.REL98_PROFILE)),
        ("Neural_Candidate_Rel98", "optimized-s2-cinsl-symbolic", CC.CPPFV.guide_factory("rel98_neural_candidate")),
    ]
    arm_results: dict[str, Any] = {}
    for nm, eng, g_fn in arm_specs:
        arm_results[nm] = _run_arm_on_cohorts(nm, eng, g_fn, all_cohorts)

    # 3. Pairwise statistical comparisons against Current_M0 and Rel98_Linear
    comparisons = {
        "Current_M0_vs_Historical_M0": _paired_comparison(arm_results["Historical_M0"]["cases"], arm_results["Current_M0"]["cases"]),
        "Current_M0_vs_CPSEQ_M0": _paired_comparison(arm_results["CPSEQ_M0"]["cases"], arm_results["Current_M0"]["cases"]),
        "Neural_Candidate_vs_Current_M0": _paired_comparison(arm_results["Current_M0"]["cases"], arm_results["Neural_Candidate_Rel98"]["cases"]),
        "Neural_Candidate_vs_Rel98_Linear": _paired_comparison(arm_results["Rel98_Linear"]["cases"], arm_results["Neural_Candidate_Rel98"]["cases"]),
        "Rel98_Linear_vs_V5_MLP86": _paired_comparison(arm_results["V5_MLP86"]["cases"], arm_results["Rel98_Linear"]["cases"]),
        "Neural_Candidate_vs_V5_MLP86": _paired_comparison(arm_results["V5_MLP86"]["cases"], arm_results["Neural_Candidate_Rel98"]["cases"]),
    }

    # 4. Run 3-seed stability check on Fresh56 + Prospective_75
    seed_stability: list[dict[str, Any]] = []
    for seed in (20261201, 20261202, 20261203):
        ckpt_p = dirs["checkpoints"] / f"resmlp16_rel98_seed_{seed}.json"
        pol_s = CC.POL.load_policy_artifact(ckpt_p)
        gf_s = lambda ps=pol_s: CC.POL.PolicyGuide(policy=ps, beta=0.75, stall_expansions=36, first_plan_only=False, goal_scoped_first_plan_only=True, local_offset_only=True, calibrated_adaptive_gate=True, min_candidates=2, m0_ambiguity_margin=1.5, timeout_mode="work_units")
        sr = _run_arm_on_cohorts(f"ResMLP16_seed_{seed}", "optimized-s2-cinsl-symbolic", gf_s, {"Fresh56": f56, "Prospective_75": p75}, check_pres_and_leak=False)
        seed_stability.append({"seed": seed, "cohorts": sr["cohorts"]})

    # 5. Run Ablations A1-A8 on Fresh56 + Prospective_75
    ablation_cohorts = {"Fresh56": f56, "Prospective_75": p75}
    def _masked_gf(prefixes: tuple[str, ...]) -> Any:
        mp = MaskedPolicyWrapper(pol_nn, prefixes)
        return lambda: CC.POL.PolicyGuide(policy=mp, beta=0.75, stall_expansions=36, first_plan_only=False, goal_scoped_first_plan_only=True, local_offset_only=True, calibrated_adaptive_gate=True, min_candidates=2, m0_ambiguity_margin=1.5, timeout_mode="work_units")

    ablation_specs = [
        ("A1_NoStatePredicates", "optimized-s2-cinsl-symbolic", _masked_gf(("rel_predicate_state:",)), None),
        ("A2_NoGroupG6", "optimized-s2-cinsl-symbolic", _masked_gf(("g6_",)), None),
        ("A3_NoGroupG2G3", "optimized-s2-cinsl-symbolic", _masked_gf(("g2_", "g3_")), None),
        ("A4_UCS_NoHeuristic", "optimized-s2-cinsl-symbolic", None, {"disable_heuristic": True}),
        ("A5_NoOpCache", "optimized-s2-cinsl-symbolic", CC.CPPFV.guide_factory("rel98_neural_candidate"), {"reuse_operator_results": False}),
        ("A6_HardSinglePlan", "optimized-s2-cinsl-symbolic", CC.CPPFV.guide_factory("rel98_neural_candidate"), {"max_plans": 1}),
        ("A7_NoDirectWitnessCut", "optimized-s2-cinsl-symbolic", None, {"enable_direct_witness_stage_b_cut": False}),
        ("A8_NoMethodNovelty", "optimized-s2-cinsl-symbolic", None, {"enable_method_novelty_continuation": False}),
    ]
    ablations: dict[str, Any] = {}
    for aname, eng, g_fn, bov in ablation_specs:
        ar = _run_arm_on_cohorts(aname, eng, g_fn, ablation_cohorts, budget_overrides=bov, check_pres_and_leak=False)
        ablations[aname] = {"cohorts": ar["cohorts"]}

    # 6. Workstream O Runtime & Footprint Benchmark
    runtime_bench = _run_workstream_o_benchmark(p75, neural_path, neural_sha)
    CC.write_json_clean(dirs["artifacts"] / "RUNTIME_AND_FOOTPRINT_BENCHMARK.json", runtime_bench)

    sci_report = {
        "schema_version": "cinsl-scientific-comparison-ablations/1",
        "campaign_id": CC.RUN_ID,
        "protocol_ref": "manifests/SCIENTIFIC_EVALUATION_PROTOCOL.json",
        "primary_arms": {k: {"engine": v["engine"], "cohorts": v["cohorts"], "k5_slices": v["k5_slices"]} for k, v in arm_results.items()},
        "paired_comparisons": comparisons,
        "neural_3_seed_stability": seed_stability,
        "ablations_A1_A8": ablations,
    }
    out_p = dirs["artifacts"] / "SCIENTIFIC_COMPARISON_AND_ABLATIONS.json"
    CC.write_json_clean(out_p, sci_report)
    print(json.dumps({
        "wrote": str(out_p),
        "p75_summary": {k: arm_results[k]["cohorts"]["Prospective_75"]["solve_rate"] for k in arm_results},
        "h150_summary": {k: arm_results[k]["cohorts"]["Holdout_150"]["solve_rate"] for k in arm_results},
        "paired_nn_vs_rel98_tot_exp": comparisons["Neural_Candidate_vs_Rel98_Linear"]["total_exp_delta"],
        "paired_nn_vs_curm0_tot_exp": comparisons["Neural_Candidate_vs_Current_M0"]["total_exp_delta"],
    }, indent=2))


if __name__ == "__main__":
    main()
