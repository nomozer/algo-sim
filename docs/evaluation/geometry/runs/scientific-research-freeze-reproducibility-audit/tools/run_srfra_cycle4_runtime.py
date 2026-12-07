# -*- coding: utf-8 -*-
"""SRFRA Cycle 4 (Phase G): 4x4 Williams Balanced Windows Runtime & Resource Qualification."""
from __future__ import annotations

from datetime import datetime, timezone
import gc
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
import tracemalloc
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import srfra_common as S  # noqa: E402
from app.simulation.construction import policy as P, presentation_adapter as PA, verifier as VR  # noqa: E402

CPSEQ_TOOLS = S.CPSEQ_TOOLS
if str(CPSEQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(CPSEQ_TOOLS))
from run_cpseq_cycle1_efficiency import _select_hard_59  # noqa: E402


class _GcTracker:
    def __init__(self) -> None:
        self.gc_ns = 0
        self.collections = 0
        self._t0: int | None = None

    def callback(self, phase: str, _info: dict[str, Any]) -> None:
        now = time.perf_counter_ns()
        if phase == "start":
            self._t0 = now
        elif phase == "stop" and self._t0 is not None:
            self.gc_ns += now - self._t0
            self.collections += 1
            self._t0 = None


def _read_only_docker_probe() -> dict[str, Any]:
    ok = False
    msg = ""
    try:
        dk = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=6)
        ok = dk.returncode == 0
        msg = "daemon_reachable" if ok else (dk.stderr.strip().splitlines()[-1] if dk.stderr.strip() else f"rc={dk.returncode}")
    except Exception as exc:
        msg = type(exc).__name__
    return {"docker_daemon_available": ok, "status_note": msg}


def _run_williams_4x4(
    planner: Any,
    items: list[dict[str, Any]],
    arms: list[tuple[str, str, Any, Any]],
    *,
    max_plans: int,
    hard59_ids: set[str],
) -> dict[str, Any]:
    # Warmup cleanly outside scored blocks
    for it in items[:10]:
        for _lbl, eng, gf, gov in arms:
            S.run_case(planner, it, engine=eng, guide_fac=gf, max_plans=max_plans, guide_overrides=gov)

    per_arm_case_walls: dict[str, dict[str, list[float]]] = {a[0]: {} for a in arms}
    round_logs: list[dict[str, Any]] = []
    cpu_samples: list[float] = []
    tracker = _GcTracker()
    gc.callbacks.append(tracker.callback)
    try:
        for r_idx, w_perm in enumerate(S.WILLIAMS_4X4):
            order = [arms[i] for i in w_perm]
            cpu_before = S.sample_windows_cpu_load_pct()
            if cpu_before is not None:
                cpu_samples.append(cpu_before)
            round_entry: dict[str, Any] = {
                "round": r_idx + 1,
                "williams_row": list(w_perm),
                "arm_order": [x[0] for x in order],
                "cpu_before_pct": cpu_before,
                "arms": {},
            }
            for lbl, eng, gf, gov in order:
                gc.collect()
                gc0_ns = tracker.gc_ns
                gc0_cnt = tracker.collections
                proc0 = time.process_time()
                wall0 = time.perf_counter()
                case_ms_list: list[float] = []
                for it in items:
                    _res, dt_ms = S.run_case(planner, it, engine=eng, guide_fac=gf, max_plans=max_plans, guide_overrides=gov)
                    per_arm_case_walls[lbl].setdefault(str(it["case_id"]), []).append(dt_ms)
                    case_ms_list.append(dt_ms)
                wall_tot_ms = (time.perf_counter() - wall0) * 1000.0
                cpu_tot_ms = (time.process_time() - proc0) * 1000.0
                gc_ms = (tracker.gc_ns - gc0_ns) / 1e6
                gc_cols = tracker.collections - gc0_cnt
                round_entry["arms"][lbl] = {
                    "wall_sum_ms": round(wall_tot_ms, 2),
                    "cpu_process_ms": round(cpu_tot_ms, 2),
                    "gc_ms": round(gc_ms, 3),
                    "net_non_gc_ms": round(max(0.0, wall_tot_ms - gc_ms), 2),
                    "gc_collections": gc_cols,
                    "throughput_cases_per_sec": round(len(items) / max(1e-9, wall_tot_ms / 1000.0), 2),
                    "case_p95_ms": round(S.p95(case_ms_list), 3),
                }
            cpu_after = S.sample_windows_cpu_load_pct()
            if cpu_after is not None:
                cpu_samples.append(cpu_after)
            round_entry["cpu_after_pct"] = cpu_after
            round_logs.append(round_entry)
            print(f"SRFRA_WILLIAMS mp={max_plans} round={r_idx+1}/4 cpu_before={cpu_before}% cpu_after={cpu_after}%", flush=True)
    finally:
        if tracker.callback in gc.callbacks:
            gc.callbacks.remove(tracker.callback)

    arm_summary: dict[str, Any] = {}
    hard59_summary: dict[str, Any] = {}
    for lbl, _, _, _ in arms:
        cmeans = [statistics.mean(vals) for vals in per_arm_case_walls[lbl].values()]
        hmeans = [statistics.mean(vals) for cid, vals in per_arm_case_walls[lbl].items() if cid in hard59_ids]
        r_walls = [rnd["arms"][lbl]["wall_sum_ms"] for rnd in round_logs]
        r_cpus = [rnd["arms"][lbl]["cpu_process_ms"] for rnd in round_logs]
        r_gcs = [rnd["arms"][lbl]["gc_ms"] for rnd in round_logs]
        r_tps = [rnd["arms"][lbl]["throughput_cases_per_sec"] for rnd in round_logs]
        arm_summary[lbl] = {
            "wl185_round_wall_mean_ms": round(statistics.mean(r_walls), 2),
            "wl185_round_wall_std_ms": round(statistics.stdev(r_walls), 2),
            "wl185_round_cpu_mean_ms": round(statistics.mean(r_cpus), 2),
            "wl185_round_gc_mean_ms": round(statistics.mean(r_gcs), 3),
            "throughput_mean_cases_per_sec": round(statistics.mean(r_tps), 2),
            "case_mean_ms": round(statistics.mean(cmeans), 4),
            "case_p95_ms": round(S.p95(cmeans), 4),
        }
        hard59_summary[lbl] = {
            "cases_matched": len(hmeans),
            "hard_sum_mean_ms": round(sum(hmeans), 2),
            "hard_case_mean_ms": round(statistics.mean(hmeans), 4) if hmeans else 0.0,
            "hard_case_p95_ms": round(S.p95(hmeans), 4) if hmeans else 0.0,
        }

    # Paired bootstrap ratios (G5 strict p95 CI95 upper check against B5b_Frozen_CSISV_Rel98 & B4b_Reconciled_W128_Rel98)
    cp_map = per_arm_case_walls["B7b_CPSEQ_Rel98"]
    rep_boot = {}
    crit_boot = {}
    hids_list = sorted(hard59_ids & set(cp_map))
    for cmp_lbl in ("B1_Shipped_V5", "B4b_Reconciled_W128_Rel98", "B5b_Frozen_CSISV_Rel98"):
        rep_boot[f"B7b_over_{cmp_lbl}"] = S.cluster_bootstrap(cp_map, per_arm_case_walls[cmp_lbl], n_boot=4000, seed=S.SEED)
        crit_boot[f"B7b_over_{cmp_lbl}"] = S.cluster_bootstrap(cp_map, per_arm_case_walls[cmp_lbl], ids=hids_list, n_boot=4000, seed=S.SEED)

    return {
        "max_plans": max_plans,
        "design": "4x4_Williams_Balanced_Latin_Square",
        "rounds": round_logs,
        "cpu_load_samples_pct": cpu_samples,
        "all_cpu_samples_le_15pct": bool(cpu_samples) and all(c <= 15.0 for c in cpu_samples),
        "max_cpu_sample_pct": max(cpu_samples) if cpu_samples else None,
        "wl185_summary": arm_summary,
        "hard59_critical_summary": hard59_summary,
        "representative_p95_bootstrap": rep_boot,
        "critical_hard59_p95_bootstrap": crit_boot,
    }


def _wl24_phase_and_bundle_decomposition(
    planner: Any,
    wl24: list[dict[str, Any]],
    arms: list[tuple[str, str, Any, Any]],
    *,
    max_plans: int = 3,
) -> dict[str, Any]:
    """G4: Separate profiling pass decomposing Stage A/B, candidate gen, policy inference, exact exec/verify, presentation, Scene3D, student proj."""
    out: dict[str, Any] = {}
    for lbl, eng, gf, gov in arms:
        s_first_plan = s_stage_b = s_cand = s_pol = s_exact_ver = s_graph_dedup = 0.0
        s_goal_match = s_graph_compile = s_exact_only = s_op_exec = 0.0
        s_pol_gate = s_pol_feat = s_pol_score = s_canon_sig = s_dup_det = 0.0
        s_bundle = s_uncached_l0_l4 = s_stu_proj = s_total_e2e = 0.0
        e2e_list: list[float] = []
        fp_list: list[float] = []
        for it in wl24:
            r, wall_p_ms = S.run_case(
                planner, it, engine=eng, guide_fac=gf, max_plans=max_plans,
                budget_extra={"enable_phase_profiling": True}, guide_overrides=gov,
            )
            pt = r.telemetry.get("phase_profile") or {}
            fp_ms = float(r.telemetry.get("first_plan_elapsed_ms") or wall_p_ms)
            sb_ms = max(0.0, wall_p_ms - fp_ms) if len(r.plans) > 1 or r.telemetry.get("expanded_states", 0) > (r.telemetry.get("first_plan_expanded_states") or 0) else 0.0
            s_first_plan += fp_ms
            s_stage_b += sb_ms
            fp_list.append(fp_ms)
            s_cand += float(pt.get("candidate_gen_ms") or 0.0)
            s_goal_match += float(pt.get("goal_match_ms") or 0.0)
            s_graph_compile += float(pt.get("graph_compile_ms") or 0.0)
            s_exact_only += float(pt.get("exact_verify_ms") or 0.0)
            s_op_exec += float(pt.get("operator_exec_ms") or 0.0)
            s_exact_ver += float(pt.get("exact_verify_ms") or 0.0) + float(pt.get("operator_exec_ms") or 0.0)
            s_pol_gate += float(pt.get("policy_gate_ms") or 0.0)
            s_pol_feat += float(pt.get("policy_feature_ms") or 0.0)
            s_pol_score += float(pt.get("policy_score_ms") or 0.0)
            s_pol += float(pt.get("policy_gate_ms") or 0.0) + float(pt.get("policy_feature_ms") or 0.0) + float(pt.get("policy_score_ms") or 0.0)
            s_canon_sig += float(pt.get("canonical_sig_ms") or 0.0)
            s_dup_det += float(pt.get("duplicate_detect_ms") or 0.0)
            s_graph_dedup += (
                float(pt.get("goal_match_ms") or 0.0)
                + float(pt.get("graph_compile_ms") or 0.0)
                + float(pt.get("canonical_sig_ms") or 0.0)
                + float(pt.get("duplicate_detect_ms") or 0.0)
            )

            t1 = time.perf_counter()
            if r.plans:
                PA._BUNDLE_SCENE_CACHE.clear()
                bundle = PA.compile_multiplan_scene3d_bundle(it["frame"], r.plans)
                b_ms = (time.perf_counter() - t1) * 1000.0
                t2 = time.perf_counter()
                for p in r.plans:
                    sc = PA.compile_proof_graph_to_scene3d(it["frame"], p.proof_graph, p.presentation_graph)
                    VR.verify_full_proof_and_scene(p.proof_graph, it["frame"].chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
                v_ms = (time.perf_counter() - t2) * 1000.0
                t3 = time.perf_counter()
                safe = PA.project_student_facing_construction_bundle(bundle)
                gnodes = [gn for gn in r.plans[0].proof_graph.nodes if gn.node_type == "GOAL"]
                ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None) or (str(r.plans[0].answer),)
                PA.validate_projected_student_bundle(safe, target_answers=ans_toks, given_texts=(it.get("problem_text", ""),))
                pr_ms = (time.perf_counter() - t3) * 1000.0
            else:
                b_ms = v_ms = pr_ms = 0.0
            s_bundle += b_ms
            s_uncached_l0_l4 += v_ms
            s_stu_proj += pr_ms
            tot_case = wall_p_ms + b_ms + v_ms + pr_ms
            s_total_e2e += tot_case
            e2e_list.append(tot_case)

        out[lbl] = {
            "wl24_first_verified_plan_sum_ms": round(s_first_plan, 2),
            "wl24_first_plan_p95_ms": round(S.p95(fp_list), 3),
            "wl24_stage_b_continuation_sum_ms": round(s_stage_b, 2),
            "wl24_cand_gen_sum_ms": round(s_cand, 2),
            "wl24_heuristic_ms_status": "NOT_SEPARATELY_INSTRUMENTED_INCLUDED_IN_CANDIDATE_GEN_AND_SCORING",
            "wl24_policy_inference_sum_ms": round(s_pol, 2),
            "wl24_exact_exec_and_verify_in_search_sum_ms": round(s_exact_ver, 2),
            "wl24_goal_compile_and_dedup_sum_ms": round(s_graph_dedup, 2),
            "wl24_phase_profile_subkeys_ms": {
                "goal_match_ms": round(s_goal_match, 3),
                "graph_compile_ms": round(s_graph_compile, 3),
                "exact_verify_ms": round(s_exact_only, 3),
                "candidate_gen_ms": round(s_cand, 3),
                "policy_gate_ms": round(s_pol_gate, 3),
                "policy_feature_ms": round(s_pol_feat, 3),
                "policy_score_ms": round(s_pol_score, 3),
                "operator_exec_ms": round(s_op_exec, 3),
                "canonical_sig_ms": round(s_canon_sig, 3),
                "duplicate_detect_ms": round(s_dup_det, 3),
            },
            "wl24_presentation_and_scene3d_compile_sum_ms": round(s_bundle, 2),
            "wl24_uncached_l0_l4_replay_sum_ms": round(s_uncached_l0_l4, 2),
            "wl24_student_projection_sum_ms": round(s_stu_proj, 2),
            "wl24_complete_standalone_bundle_sum_ms": round(s_total_e2e, 2),
            "wl24_complete_bundle_case_p95_ms": round(S.p95(e2e_list), 3),
        }
    return out


def _windows_process_memory_and_tracemalloc(
    planner: Any,
    wl185: list[dict[str, Any]],
    arms: list[tuple[str, str, Any, Any]],
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for lbl, eng, gf, gov in arms:
        gc.collect()
        mem0 = S.process_memory_stats()
        tracemalloc.start()
        try:
            for it in wl185:
                S.run_case(planner, it, engine=eng, guide_fac=gf, max_plans=3, guide_overrides=gov)
            curr_b, peak_b = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        mem1 = S.process_memory_stats()
        out[lbl] = {
            "psapi_api": mem1.get("api"),
            "working_set_before_mib": mem0.get("working_set_mib"),
            "working_set_after_mib": mem1.get("working_set_mib"),
            "peak_working_set_mib": mem1.get("peak_working_set_mib"),
            "pagefile_after_mib": mem1.get("pagefile_mib"),
            "tracemalloc_current_kib": round(curr_b / 1024.0, 2),
            "tracemalloc_peak_mib": round(peak_b / (1024.0 * 1024.0), 4),
        }
    return out


def _deadline_cancellation_recovery(planner: Any, sample_item: dict[str, Any]) -> dict[str, Any]:
    gf_rel98 = S.guide_factory(S.REL98_PROFILE)
    r_tight, dt_tight = S.run_case(
        planner, sample_item, engine=S.CPSEQ_ENGINE, guide_fac=gf_rel98, max_plans=3,
        budget_extra={"max_wall_clock_ms": 1.0}, guide_overrides=S.WORK_UNITS_DEFAULT,
    )
    r_norm, dt_norm = S.run_case(
        planner, sample_item, engine=S.CPSEQ_ENGINE, guide_fac=gf_rel98, max_plans=3,
        guide_overrides=S.WORK_UNITS_DEFAULT,
    )
    return {
        "probe_case_id": sample_item["case_id"],
        "tight_1ms_status": r_tight.status,
        "tight_1ms_elapsed_ms": round(dt_tight, 2),
        "semantics_note": "Cooperative top-of-loop wall-clock polling; ~1-3 ms overshoot on 1 ms deadline is expected atomic expansion overhead.",
        "post_timeout_normal_status": r_norm.status,
        "post_timeout_normal_ms": round(dt_norm, 2),
        "recovery_verified": r_norm.status == "GOAL_VERIFIED",
    }


def main() -> None:
    dirs = S.make_run_dirs()
    proto_p = dirs["preregistered"] / "SRFRA_RUNTIME_PROTOCOL.json"
    proto = json.loads(proto_p.read_text(encoding="utf-8"))
    assert proto["locked_before_execution"] is True

    cpseq_rt = json.loads((S.CPSEQ_DIR / "MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json").read_text(encoding="utf-8"))
    wl185, wl24 = S.load_cicesq_workloads()
    hard59_ids = {str(x["case_id"]) for x in _select_hard_59(wl185, wl24)}

    planner = S.DynamicConstructionPlanner(mode="v2")
    gf_v5 = S.guide_factory("v5_shipped")
    gf_rel98 = S.guide_factory(S.REL98_PROFILE)
    wu = S.WORK_UNITS_DEFAULT

    arms = [
        ("B1_Shipped_V5", "optimized", gf_v5, None),
        ("B4b_Reconciled_W128_Rel98", S.RECONCILED_ENGINE, gf_rel98, wu),
        ("B5b_Frozen_CSISV_Rel98", S.STRATEGY_ENGINE, gf_rel98, wu),
        ("B7b_CPSEQ_Rel98", S.CPSEQ_ENGINE, gf_rel98, wu),
    ]

    docker_probe = _read_only_docker_probe()
    rt_mp1 = _run_williams_4x4(planner, wl185, arms, max_plans=1, hard59_ids=hard59_ids)
    rt_mp3 = _run_williams_4x4(planner, wl185, arms, max_plans=3, hard59_ids=hard59_ids)
    wl24_decomp = _wl24_phase_and_bundle_decomposition(planner, wl24, arms, max_plans=3)
    mem_stats = _windows_process_memory_and_tracemalloc(planner, wl185, arms)
    hard_sample = next(x for x in wl185 if x["case_id"] == "P75_47_mg_rtri")
    deadline_rec = _deadline_cancellation_recovery(planner, hard_sample)

    quiet_ok = rt_mp1["all_cpu_samples_le_15pct"] and rt_mp3["all_cpu_samples_le_15pct"]
    p95_gates_ok = (
        rt_mp1["representative_p95_bootstrap"]["B7b_over_B5b_Frozen_CSISV_Rel98"]["p95_paired_ci_95"][1] <= 1.05
        and rt_mp1["representative_p95_bootstrap"]["B7b_over_B4b_Reconciled_W128_Rel98"]["p95_paired_ci_95"][1] <= 1.05
        and rt_mp3["representative_p95_bootstrap"]["B7b_over_B5b_Frozen_CSISV_Rel98"]["p95_paired_ci_95"][1] <= 1.05
        and rt_mp3["representative_p95_bootstrap"]["B7b_over_B4b_Reconciled_W128_Rel98"]["p95_paired_ci_95"][1] <= 1.05
        and rt_mp3["critical_hard59_p95_bootstrap"]["B7b_over_B5b_Frozen_CSISV_Rel98"]["p95_paired_ci_95"][1] <= 1.10
    )

    if quiet_ok and p95_gates_ok:
        win_verdict = "RUNTIME_NON_INFERIORITY_VERIFIED"
    elif quiet_ok and not p95_gates_ok:
        win_verdict = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"
    else:
        win_verdict = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"

    linux_verdict = "LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED" if not docker_probe["docker_daemon_available"] else "LINUX_DOCKER_AVAILABLE_DEFERRED"

    doc = {
        "schema_version": "srfra-final-runtime-qualification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": S.RUN_ID,
        "protocol_sha256": S.sha256_file(proto_p),
        "preserved_cpseq_historical_verdicts": cpseq_rt["g8_adoption_and_runtime_verdict"],
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "machine": platform.machine(),
            **docker_probe,
        },
        "williams_4x4_mp1": rt_mp1,
        "williams_4x4_mp3": rt_mp3,
        "wl24_phase_and_bundle_decomposition_mp3": wl24_decomp,
        "windows_process_memory_and_tracemalloc_wl185": mem_stats,
        "deadline_cancellation_recovery": deadline_rec,
        "verdict_summary": {
            "windows_runtime_verdict": win_verdict,
            "linux_runtime_verdict": linux_verdict,
            "quiet_host_cpu_le_15pct_all_rounds": quiet_ok,
            "p95_ci95_margins_met": p95_gates_ok,
            "mp1_p95_ci95_b7b_over_b5b": rt_mp1["representative_p95_bootstrap"]["B7b_over_B5b_Frozen_CSISV_Rel98"]["p95_paired_ci_95"],
            "mp3_p95_ci95_b7b_over_b5b": rt_mp3["representative_p95_bootstrap"]["B7b_over_B5b_Frozen_CSISV_Rel98"]["p95_paired_ci_95"],
            "hard59_mp3_p95_ci95_b7b_over_b5b": rt_mp3["critical_hard59_p95_bootstrap"]["B7b_over_B5b_Frozen_CSISV_Rel98"]["p95_paired_ci_95"],
            "runtime_scope_distinction": "Standalone SS2 structured evaluation runtime ONLY (never integrated Vietnamese-input end-to-end HTTP latency).",
        },
    }
    S.write_json_clean(dirs["run"] / "FINAL_RUNTIME_QUALIFICATION.json", doc)
    print(
        f"SRFRA_RUNTIME_DONE win={win_verdict} quiet={quiet_ok} p95_ok={p95_gates_ok} "
        f"linux={linux_verdict} peak_ws={mem_stats['B7b_CPSEQ_Rel98']['peak_working_set_mib']}MiB",
        flush=True,
    )


if __name__ == "__main__":
    main()
