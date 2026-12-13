# -*- coding: utf-8 -*-
"""Cycle 3.3 — Isolated Docker Linux 4c/4g Runtime Qualification + Combined Cycle 3 Receipt (CICESQ).

Runs completely read-only & network-disabled (`--rm --cpus=4 --memory=4g --network=none -e ALLOW_LIVE_AI=0`)
inside `axo-backend-c166:base` with `-v <WT>:/work:ro`, measuring:
  - Cold start & Python import latency
  - Model artifact load latency & RSS delta (`v5_shipped` and `unified_rel98_consolidated`)
  - Warm 5-round interleaved mp=1 and mp=3 across the /work-resident 24-case cross-domain workload
    (with strictly separated `p95_ratio` paired cluster CI95 and `mean_ratio` paired cluster CI95 +
     plan-count-matched breakdown)
  - Cgroup / /proc/self/status peak RAM (MiB)
  - Worker concurrency 1 / 2 / 4 throughput (cases/s)
  - Cancellation timeout & immediate recovery
  - End-to-end complete verified student bundle generation + zero leakage check

On the host, merges Cycle 3.1 (12-milestone + ReplayCache), Cycle 3.2 (Win32 M4 + 5-round + concurrency),
and Cycle 3.3 (Docker Linux 4c/4g) into `FINAL_MATCHED_RUNTIME_QUALIFICATION.json` with 0 path leaks.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

FORBIDDEN_PATH_TOKENS = tuple(f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp"))
CONTAINER_REPO = Path("/work") if Path("/work/backend/app").is_dir() else Path(__file__).resolve().parents[6]
BACKEND_DIR = CONTAINER_REPO / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
RUN_DIR = CONTAINER_REPO / "docs/evaluation/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification"
RECEIPTS_DIR = RUN_DIR / "runtime_receipts"


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def _p95(vals: list[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil(0.95 * len(s))) - 1))
    return round(float(s[idx]), 4)


def _compute_separated_ci(
    cand_by_case: dict[str, list[float]],
    base_by_case: dict[str, list[float]],
    *,
    case_ids: list[str] | None = None,
    seed: int = 20261205,
    n_boot: int = 4000,
) -> dict[str, Any]:
    cids = sorted(case_ids if case_ids is not None else (set(cand_by_case) & set(base_by_case)))
    c_clusters = [cand_by_case[c] for c in cids if cand_by_case.get(c) and base_by_case.get(c)]
    b_clusters = [base_by_case[c] for c in cids if cand_by_case.get(c) and base_by_case.get(c)]
    n_cl = len(c_clusters)
    if n_cl == 0:
        return {"clusters": 0, "p95_ratio": 1.0, "p95_paired_ci_95": [1.0, 1.0], "mean_ratio": 1.0, "mean_paired_ci_95": [1.0, 1.0]}
    c_flat = [x for cl in c_clusters for x in cl]
    b_flat = [x for cl in b_clusters for x in cl]
    pair_r = [statistics.mean(c_clusters[i]) / max(1e-6, statistics.mean(b_clusters[i])) for i in range(n_cl)]
    rng = random.Random(seed)
    bp95, bmean, bpair = [], [], []
    for _ in range(n_boot):
        idxs = [rng.randrange(n_cl) for _ in range(n_cl)]
        bc = [x for i in idxs for x in c_clusters[i]]
        bb = [x for i in idxs for x in b_clusters[i]]
        bp95.append(_p95(bc) / max(1e-6, _p95(bb)))
        bmean.append((sum(bc) / max(1, len(bc))) / max(1e-6, (sum(bb) / max(1, len(bb)))))
        bpair.append(sum(pair_r[i] for i in idxs) / n_cl)
    bp95.sort()
    bmean.sort()
    bpair.sort()
    lo_i = max(0, int(0.025 * n_boot))
    hi_i = min(n_boot - 1, int(0.975 * n_boot))
    pt_cand_p95 = _p95(c_flat)
    pt_base_p95 = _p95(b_flat)
    pt_cand_m = round(statistics.mean(c_flat), 4)
    pt_base_m = round(statistics.mean(b_flat), 4)
    return {
        "clusters": n_cl,
        "samples_per_arm": len(c_flat),
        "cand_p95_ms": pt_cand_p95,
        "base_p95_ms": pt_base_p95,
        "p95_ratio": round(pt_cand_p95 / max(1e-6, pt_base_p95), 4),
        "p95_paired_ci_95": [round(bp95[lo_i], 4), round(bp95[hi_i], 4)],
        "cand_mean_ms": pt_cand_m,
        "base_mean_ms": pt_base_m,
        "mean_ratio": round(pt_cand_m / max(1e-6, pt_base_m), 4),
        "mean_paired_ci_95": [round(bmean[lo_i], 4), round(bmean[hi_i], 4)],
        "paired_per_case_ratio_mean": round(statistics.mean(pair_r), 4),
        "paired_per_case_ratio_ci_95": [round(bpair[lo_i], 4), round(bpair[hi_i], 4)],
    }


def _read_linux_mem() -> dict[str, Any]:
    out: dict[str, Any] = {}
    status_p = Path("/proc/self/status")
    if status_p.is_file():
        for ln in status_p.read_text(encoding="utf-8", errors="ignore").splitlines():
            for k, outk in (("VmRSS:", "vm_rss_mib"), ("VmHWM:", "vm_hwm_mib")):
                if ln.startswith(k):
                    toks = ln.split()
                    if len(toks) >= 2 and toks[1].isdigit():
                        out[outk] = round(int(toks[1]) / 1024.0, 3)
    for cg_name, outk in (("/sys/fs/cgroup/memory.peak", "cgroup_memory_peak_mib"), ("/sys/fs/cgroup/memory.current", "cgroup_memory_current_mib")):
        p = Path(cg_name)
        if p.is_file():
            try:
                out[outk] = round(int(p.read_text(encoding="utf-8").strip()) / (1024.0 * 1024.0), 3)
            except Exception:
                pass
    return out


def _build_self_contained_185_and_24_workloads() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(BACKEND_DIR / "tests/geometry")):
        if _p not in sys.path:
            sys.path.insert(0, _p)

    import evaluate_session2_construction as S2  # noqa: E402
    from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
    from app.simulation.construction.operators import GoalSpec  # noqa: E402
    from app.simulation.construction.state import PendingConstruction, build_initial_frame  # noqa: E402

    p75_raw = json.loads((CONTAINER_REPO / "docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json").read_text(encoding="utf-8"))
    wl185: list[dict[str, Any]] = []
    for c in p75_raw["cases"]:
        pend = [PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {}) for p in c["pending"]]
        fr = build_initial_frame(case_id=c["case_id"], problem_text=c["problem_text"], solid_spec=c["solid_spec"], chart_premises=c["chart_premises"], pending_constructions=pend, length_unit="a")
        gs = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in c["goal_specs"])
        wl185.append({"case_id": c["case_id"], "cohort": "Prospective_75", "expected_positive": True, "problem_text": c["problem_text"], "frame": fr, "goal_specs": gs})

    for c in S2.build_prospective_s2_cases():
        fr = build_initial_frame(case_id=c["case_id"], problem_text=c["problem_text"], solid_spec=c["solid_spec"], chart_premises=c["chart_premises"], pending_constructions=c["pending"], length_unit="a")
        wl185.append({"case_id": c["case_id"], "cohort": "S2_48", "expected_positive": c["expected_status"] == "GOAL_VERIFIED", "problem_text": c["problem_text"], "frame": fr, "goal_specs": tuple(c["goal_specs"])})

    p6_doc = json.loads((RUN_DIR / "fixtures/ss1_phase6_62_served_payloads.json").read_text(encoding="utf-8"))
    for c in p6_doc["records"]:
        cid = str(rec_cid := c["case_id"])
        pt = str(c["problem_text"])
        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=c["typed_fact_next"])
        assert br.accepted and br.frame is not None, f"Docker bridge failed on {cid}: {br.source_gate_code}"
        wl185.append({"case_id": rec_cid, "cohort": "SS1_Phase6", "expected_positive": True, "problem_text": pt, "frame": br.frame, "goal_specs": tuple(br.goal_specs)})

    for idx, it in enumerate(wl185):
        it["uid"] = f"{it['cohort']}::{idx:03d}::{it['case_id']}"

    by_id = {it["case_id"]: it for it in wl185}
    p75_picks = [by_id["P75_70_m0_regtri_vol"]] + [it for it in wl185 if it["cohort"] == "Prospective_75" and it["case_id"] != "P75_70_m0_regtri_vol"][:7]
    s2_picks = [it for it in wl185 if it["cohort"] == "S2_48" and it["expected_positive"]][:4] + [it for it in wl185 if it["cohort"] == "S2_48" and not it["expected_positive"]][:2]
    ss1_picks = [by_id[cid] for cid in ("ENT_CYLINDER_NAMED", "ENT_CONE_NAMED", "SEC_CURVED_AXIAL", "SEC_CONE_RATIO_SUBSOLID", "GOAL_RESIDUAL_VOLUME", "P4_C2_AXIS_POINT_SECTION", "P4_C4_CONE_CIRCUM_EXPLICIT_CENTER", "P6_DESC_1", "P6_DESC_2", "P6_AXIAL_1")]
    wl24 = [*p75_picks, *s2_picks, *ss1_picks]
    return wl185, wl24


def _run_interleaved_docker(
    planner: Any,
    items: list[dict[str, Any]],
    arms: list[tuple[str, str, Any]],
    *,
    SearchBudget: Any,
    P: Any,
    compile_multiplan_scene3d_bundle: Any = None,
    project_student_facing_construction_bundle: Any = None,
    include_student_projection: bool = False,
) -> dict[str, Any]:
    by_mp: dict[str, Any] = {}
    for mp_k in (1, 3):
        walls: dict[str, dict[str, list[float]]] = {a[0]: {it["uid"]: [] for it in items} for a in arms}
        plans_cnt: dict[str, dict[str, list[int]]] = {a[0]: {it["uid"]: [] for it in items} for a in arms}
        rng = random.Random(20261205 + mp_k + (1000 if include_student_projection else 0))
        for _r in range(5):
            order = list(arms)
            rng.shuffle(order)
            for aname, eng, fac in order:
                bd = SearchBudget(max_plans=mp_k, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES[eng])
                for it in items:
                    g = fac(it["frame"], it["goal_specs"], mp_k) if fac else None
                    ts = time.perf_counter()
                    res = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=it["frame"], goal_specs=it["goal_specs"], budget=bd)
                    if include_student_projection and res.status == "GOAL_VERIFIED" and res.plans:
                        bun = compile_multiplan_scene3d_bundle(it["frame"], res.plans)
                        _sb = project_student_facing_construction_bundle(bun)
                    walls[aname][it["uid"]].append((time.perf_counter() - ts) * 1000.0)
                    plans_cnt[aname][it["uid"]].append(len(res.plans))

        s_mp: dict[str, Any] = {}
        for aname, _e, _f in arms:
            flat_w = [x for arr in walls[aname].values() for x in arr]
            matched_ids = [it["uid"] for it in items if statistics.median(plans_cnt[aname][it["uid"]]) == statistics.median(plans_cnt["v5_shipped_optimized"][it["uid"]])]
            entry: dict[str, Any] = {
                "cases": len(items),
                "samples": len(flat_w),
                "mean_ms": round(statistics.mean(flat_w), 3),
                "p95_ms": _p95(flat_w),
                "total_plan_slots": sum(sum(v) for v in plans_cnt[aname].values()),
                "vs_v5_shipped_all": _compute_separated_ci(walls[aname], walls["v5_shipped_optimized"]) if aname != "v5_shipped_optimized" else None,
                "plan_count_matched_cases_count": len(matched_ids),
                "vs_v5_shipped_plan_matched": _compute_separated_ci(walls[aname], walls["v5_shipped_optimized"], case_ids=matched_ids) if (aname != "v5_shipped_optimized" and matched_ids) else None,
            }
            if mp_k == 3 and aname == "unified_rel98_consolidated" and not include_student_projection:
                deltas = []
                for uid in matched_ids:
                    cm = statistics.mean(walls[aname][uid])
                    bm = statistics.mean(walls["v5_shipped_optimized"][uid])
                    deltas.append({
                        "uid": uid,
                        "delta_ms": round(cm - bm, 3),
                        "cand_mean_ms": round(cm, 3),
                        "base_mean_ms": round(bm, 3),
                        "cand_plans": int(statistics.median(plans_cnt[aname][uid])),
                        "base_plans": int(statistics.median(plans_cnt["v5_shipped_optimized"][uid])),
                    })
                entry["top_5_plan_matched_mp3_deltas_ms"] = sorted(deltas, key=lambda d: d["delta_ms"], reverse=True)[:5]
            s_mp[aname] = entry
        by_mp[f"max_plans_{mp_k}"] = s_mp
    return by_mp


def _run_docker_worker() -> int:
    # 1. Cold import probe in fresh python child process
    cold_cmd = [sys.executable, "-c", "import sys, time; sys.path.insert(0, '/work/backend'); t0=time.perf_counter(); from app.simulation.construction import planner, policy; print(round((time.perf_counter()-t0)*1000.0, 3))"]
    cold_cp = subprocess.run(cold_cmd, capture_output=True, text=True, check=True)
    cold_import_ms = float(cold_cp.stdout.strip().splitlines()[-1])

    sys.path.insert(0, str(BACKEND_DIR))
    from app.simulation.construction import policy as P  # noqa: E402
    from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
    from app.simulation.construction.presentation_adapter import (  # noqa: E402
        compile_multiplan_scene3d_bundle,
        project_student_facing_construction_bundle,
        validate_projected_student_bundle,
    )
    from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402

    # 2. Model load timing & RSS before/after
    mem_before = _read_linux_mem()
    P._VERIFIED_POLICIES.clear()
    t0 = time.perf_counter()
    pol_v5 = P._load_pinned_policy(str(BACKEND_DIR / P.DEFAULT_MODEL2_POLICY_PATH), P.DEFAULT_MODEL2_POLICY_SHA256)
    v5_load_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    t1 = time.perf_counter()
    pol_rel98 = P._load_pinned_policy(str(BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH), P.UNIFIED_REL98_MODEL2_POLICY_SHA256)
    rel98_load_ms = round((time.perf_counter() - t1) * 1000.0, 3)
    mem_after_load = _read_linux_mem()

    wl185, wl24 = _build_self_contained_185_and_24_workloads()
    planner = DynamicConstructionPlanner(mode="v2")

    v5_fac = lambda _f, _g, _m: P.PolicyGuide(policy=pol_v5, beta=0.5, first_plan_only=True, goal_scoped_first_plan_only=False, rekey_frontier_on_stop=True, stall_expansions=24, warmup_m0_expansions=0, share_operator_results=True)
    rel98_fac = lambda _f, _g, _m: P.PolicyGuide(policy=pol_rel98, beta=0.75, first_plan_only=False, goal_scoped_first_plan_only=True, rekey_frontier_on_stop=True, stall_expansions=36, warmup_m0_expansions=0, share_operator_results=True, fast_linear_scoring=True, skip_single_candidate=True, local_offset_only=True, calibrated_adaptive_gate=True, min_candidates=2, m0_ambiguity_margin=1.5, enforce_trained_domain_guard=False, mixed_domain_mode="selective_normalized")

    arms = [
        ("v5_shipped_optimized", "optimized", v5_fac),
        ("m0_s2_certified_deep", "optimized-s2-deep-prereq-certified", None),
        ("unified_rel98_consolidated", "optimized-s2-deep-prereq-certified", rel98_fac),
    ]

    # Warmup
    for _aname, eng, fac in arms:
        for it in wl24[:3]:
            g = fac(it["frame"], it["goal_specs"], 3) if fac else None
            _ = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=it["frame"], goal_specs=it["goal_specs"], budget=SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES[eng]))

    # 3a. Primary Powered 185-case /work:ro Linux 4c/4g Workload (planner-only matching Historical M4)
    primary_185 = _run_interleaved_docker(planner, wl185, arms, SearchBudget=SearchBudget, P=P, include_student_projection=False)

    # 3b. Secondary 24-case E2E Student-Bundle Workload
    by_mp = _run_interleaved_docker(
        planner, wl24, arms, SearchBudget=SearchBudget, P=P,
        compile_multiplan_scene3d_bundle=compile_multiplan_scene3d_bundle,
        project_student_facing_construction_bundle=project_student_facing_construction_bundle,
        include_student_projection=True,
    )

    # 3c. Dedicated post-timing verification pass for all positive Docker student bundles + uncached L0-L4 replay
    student_checked = student_valid = 0
    bd3_chk = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])
    for it in wl24:
        g_chk = rel98_fac(it["frame"], it["goal_specs"], 3)
        res_chk = P.plan_with_policy_fallback(planner, policy_guide=g_chk, share_deadline=True, frame=it["frame"], goal_specs=it["goal_specs"], budget=bd3_chk)
        if res_chk.status == "GOAL_VERIFIED" and res_chk.plans:
            bun_chk = compile_multiplan_scene3d_bundle(it["frame"], res_chk.plans)
            sb_chk = project_student_facing_construction_bundle(bun_chk)
            chk = validate_projected_student_bundle(sb_chk, target_answers=list((res_chk.plans[0].answers or {}).values()), given_texts=[it["problem_text"]])
            student_checked += 1
            if chk["valid"]:
                student_valid += 1
            for pl_i, pd in enumerate(bun_chk["plans"]):
                sc3d = pd["scene3d"]
                if not verify_full_proof_and_scene(res_chk.plans[pl_i].proof_graph, it["frame"].chart_metric, scene3d=sc3d, strict_node_replay=True).passed:
                    raise AssertionError(f"Docker L0-L4 failed on {it['case_id']}")

    # 4. Worker concurrency 1 / 2 / 4 inside 4c/4g container
    conc: dict[str, Any] = {}
    sample = wl24[:12]
    bd3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])

    def _run_one(it: dict[str, Any]) -> tuple[str, int]:
        lp = DynamicConstructionPlanner(mode="v2")
        r = P.plan_with_policy_fallback(lp, policy_guide=rel98_fac(it["frame"], it["goal_specs"], 3), frame=it["frame"], goal_specs=it["goal_specs"], budget=bd3)
        return r.status, len(r.plans)

    for w in (1, 2, 4):
        t0 = time.perf_counter()
        if w == 1:
            outs = [_run_one(it) for it in sample]
        else:
            with ThreadPoolExecutor(max_workers=w) as ex:
                outs = list(ex.map(_run_one, sample))
        el_s = max(1e-6, time.perf_counter() - t0)
        ok_n = sum(1 for it, (st, pls) in zip(sample, outs) if (not it["expected_positive"]) or (st == "GOAL_VERIFIED" and pls >= 1))
        conc[f"workers_{w}"] = {"cases": len(sample), "elapsed_s": round(el_s, 4), "throughput_cases_per_s": round(len(sample) / el_s, 2), "ok": f"{ok_n}/{len(sample)}"}

    # 5. Cancellation & recovery
    pos0 = next(it for it in sample if it["expected_positive"])
    r_to = planner.plan(frame=pos0["frame"], goal_specs=pos0["goal_specs"], budget=SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=0.001, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"]))
    r_rec = planner.plan(frame=pos0["frame"], goal_specs=pos0["goal_specs"], budget=bd3)
    mem_end = _read_linux_mem()

    # Docker qualification verdict strictly on powered 185-case benchmark + plan-matched honesty rule
    p_mp1_all = primary_185["max_plans_1"]["unified_rel98_consolidated"]["vs_v5_shipped_all"]
    p_mp3_all = primary_185["max_plans_3"]["unified_rel98_consolidated"]["vs_v5_shipped_all"]
    p_mp1_mat = primary_185["max_plans_1"]["unified_rel98_consolidated"]["vs_v5_shipped_plan_matched"]
    p_mp3_mat = primary_185["max_plans_3"]["unified_rel98_consolidated"]["vs_v5_shipped_plan_matched"]
    if (
        p_mp1_all["p95_paired_ci_95"][1] <= 1.05
        and p_mp3_all["p95_paired_ci_95"][1] <= 1.05
        and student_checked > 0
        and student_valid == student_checked
        and r_rec.status == "GOAL_VERIFIED"
    ):
        verdict = "RUNTIME_NON_INFERIORITY_QUALIFIED_DOCKER_4C4G"
    elif (
        p_mp1_mat["p95_ratio"] <= 1.05
        and p_mp1_mat["mean_ratio"] <= 1.05
        and p_mp3_mat["p95_ratio"] <= 1.05
        and p_mp3_mat["mean_ratio"] <= 1.05
    ):
        verdict = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"
    else:
        verdict = "RUNTIME_LATENCY_REGRESSION"

    payload = {
        "schema_version": "cicesq-cycle3-docker-linux-4c4g/2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "container_constraints": {"image": "axo-backend-c166:base", "cpus": 4, "memory": "4g", "network": "none", "python": sys.version.split()[0], "platform": sys.platform},
        "cold_start_import_ms": cold_import_ms,
        "artifact_load_ms": {"v5_shipped": v5_load_ms, "unified_rel98_consolidated": rel98_load_ms},
        "linux_memory": {"before_load": mem_before, "after_load": mem_after_load, "end_of_run": mem_end},
        "primary_185_powered_workload": primary_185,
        "warm_5round_interleaved": by_mp,
        "concurrency": conc,
        "cancellation_recovery": {"tiny_deadline_status": r_to.status, "failed_closed": r_to.status != "GOAL_VERIFIED", "recovered_cleanly": r_rec.status == "GOAL_VERIFIED" and len(r_rec.plans) >= 1},
        "verified_student_bundles_in_docker": {"checked": student_checked, "valid_zero_leak": student_valid},
        "docker_qualification_verdict": verdict,
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def _merge_final_cycle3_report(docker_doc: dict[str, Any]) -> None:
    prof_doc = json.loads((RECEIPTS_DIR / "cycle3_12milestone_profiling_and_replay_cache_audit.json").read_text(encoding="utf-8"))
    win_doc = json.loads((RECEIPTS_DIR / "cycle3_win32_runtime_receipt.json").read_text(encoding="utf-8"))

    win_v = win_doc["win32_qualification_verdict"]
    doc_v = docker_doc["docker_qualification_verdict"]
    if win_v == "RUNTIME_NON_INFERIORITY_QUALIFIED_WIN32" and doc_v == "RUNTIME_NON_INFERIORITY_QUALIFIED_DOCKER_4C4G":
        overall_v = "RUNTIME_NON_INFERIORITY_QUALIFIED_WIN32_AND_DOCKER"
    elif "REGRESSION" in win_v or "REGRESSION" in doc_v:
        overall_v = "RUNTIME_LATENCY_REGRESSION"
    else:
        overall_v = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"

    final_doc = {
        "schema_version": "cicesq-final-matched-runtime-qualification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "selected_candidate": {
            "search_engine": "optimized-s2-deep-prereq-certified",
            "policy_profile": "unified_rel98_consolidated",
            "reuse_verified_proof_fragments": False,
            "replay_cache_decision_from_profiling": prof_doc["replay_cache_audit"]["phase_a5_simplicity_decision"],
        },
        "separate_estimands_policy": "p95_ratio + p95_paired_ci_95 reported separately from mean_ratio + mean_paired_ci_95 and paired_per_case_ratio; cluster unit = distinct_case_cluster (4000 bootstrap reps, seed=20261205).",
        "milestones_12_and_replay_cache": prof_doc,
        "win32_qualification": win_doc,
        "docker_linux_4c4g_qualification": docker_doc,
        "overall_runtime_qualification_verdict": overall_v,
    }
    _assert_zero_paths(final_doc, "FINAL_MATCHED_RUNTIME_QUALIFICATION.json")
    (RUN_DIR / "FINAL_MATCHED_RUNTIME_QUALIFICATION.json").write_text(json.dumps(final_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote FINAL_MATCHED_RUNTIME_QUALIFICATION.json | Win32={win_v} | Docker={doc_v} | Overall={overall_v}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    if args.worker:
        return _run_docker_worker()

    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    wt_host = str(Path(__file__).resolve().parents[6])
    rel_script = "/work/docs/evaluation/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools/run_cicesq_cycle3_runtime_docker.py"
    cmd = [
        "docker", "run", "--rm", "--cpus=4", "--memory=4g", "--network=none",
        "-e", "ALLOW_LIVE_AI=0", "-e", "ALGOSIM_DISABLE_DOTENV=1", "-e", "GEMINI_API_KEY=",
        "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONUTF8=1",
        "-v", f"{wt_host}:/work:ro",
        "axo-backend-c166:base", "python3", rel_script, "--worker",
    ]
    print("[Cycle3 Docker] Launching isolated 4c/4g Linux container (--network=none, ro mount)...", flush=True)
    cp = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if cp.returncode != 0:
        raise RuntimeError(f"Docker worker failed rc={cp.returncode}:\n{cp.stderr}\n{cp.stdout}")
    docker_doc = json.loads(cp.stdout.strip().splitlines()[-1])
    _assert_zero_paths(docker_doc, "cycle3_docker_linux_4c4g_receipt.json")
    (RECEIPTS_DIR / "cycle3_docker_linux_4c4g_receipt.json").write_text(json.dumps(docker_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote cycle3_docker_linux_4c4g_receipt.json | verdict={docker_doc['docker_qualification_verdict']}")
    _merge_final_cycle3_report(docker_doc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
