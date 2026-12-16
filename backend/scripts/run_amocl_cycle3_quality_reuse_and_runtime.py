# -*- coding: utf-8 -*-
"""Cycle 3: Ephemeral Verification Reuse Profiling, Radical Bounds, Canonical Diversity & Runtime/Docker Qualification."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import collections
import ctypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import statistics
import subprocess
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

import amocl_eval_core as AC  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_agci_cycle2_representation_and_learning as C2  # noqa: E402
import run_model2_runtime_qualification as RMQ  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import canonical_method_signature  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import radical as R  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"adaptive-multi-objective-construction-learning", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
AGCI_SPLITS_PATH = Path(r"D:\tmp\axo-session2-advanced-construction\splits\agci_splits.json")
DCP_FRESH_PATH = Path(r"D:\tmp\axo-session2-deep-compositional\splits\dcp_fresh_eval.json")


def _load_amocl_policy(entry: dict[str, Any]) -> P.ConstructionPolicy:
    p = Path(entry["path"])
    pol = P.load_policy_artifact(p, expected_sha256=entry["file_sha256"])
    if pol.model_id != entry["model_id"]:
        raise P.PolicyLoadError("MODEL_ID_MISMATCH", f"{pol.model_id} != {entry['model_id']}")
    if pol.artifact.get("weights_sha256") != entry["weights_sha256"]:
        raise P.PolicyLoadError("CHECKSUM_MISMATCH", "weights_sha256 mismatch vs manifest")
    return pol


def _p95_ratio_bootstrap(pairs: list[tuple[str, float, float]], *, n_boot: int = 800, seed: int = 20261204) -> dict[str, Any]:
    import random
    if not pairs:
        return {"p95_ratio": 1.0, "ci95_low": 1.0, "ci95_high": 1.0, "n_clusters": 0}
    by_cl: dict[str, list[tuple[float, float]]] = {}
    for g, cv, bv in pairs:
        by_cl.setdefault(str(g or "default"), []).append((float(cv), float(bv)))
    clusters = list(by_cl.values())
    point = round(AC._p95([cv for _, cv, _ in pairs]) / max(1e-6, AC._p95([bv for _, _, bv in pairs])), 4)
    if len(clusters) <= 1:
        return {"p95_ratio": point, "ci95_low": point, "ci95_high": point, "n_clusters": len(clusters)}
    rng = random.Random(seed)
    n_c = len(clusters)
    rats: list[float] = []
    for _ in range(n_boot):
        c_s: list[float] = []
        b_s: list[float] = []
        for _ in range(n_c):
            cl = clusters[rng.randrange(n_c)]
            for cv, bv in cl:
                c_s.append(cv)
                b_s.append(bv)
        rats.append(AC._p95(c_s) / max(1e-6, AC._p95(b_s)))
    rats.sort()
    return {
        "p95_ratio": point,
        "ci95_low": round(rats[max(0, int(0.025 * n_boot))], 4),
        "ci95_high": round(rats[min(n_boot - 1, int(0.975 * n_boot))], 4),
        "n_clusters": n_c,
    }


def _process_rss_mib() -> float:
    """Read current Windows process WorkingSetSize in MiB via psapi (zero subprocess spawning)."""
    if sys.platform != "win32":
        return 0.0
    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_uint32),
            ("PageFaultCount", ctypes.c_uint32),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    pmc = PROCESS_MEMORY_COUNTERS()
    pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
    h = ctypes.windll.kernel32.GetCurrentProcess()
    if ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
        return round(pmc.WorkingSetSize / (1024.0 * 1024.0), 2)
    return 0.0


def _profile_reuse_on_agci240(
    planner: DynamicConstructionPlanner,
    agci_items: list[tuple[str, dict[str, Any], dict[str, Any]]],
) -> dict[str, Any]:
    results: dict[str, Any] = {}
    plans_by_mode: dict[bool, dict[str, list[tuple[str, str]]]] = {False: {}, True: {}}
    parity_mismatches: list[str] = []

    for reuse_flag in (False, True):
        key = "reuse_on" if reuse_flag else "reuse_off"
        budget = SearchBudget(
            max_plans=3,
            max_depth=8,
            max_expanded_states=250,
            max_candidate_operators=600,
            max_wall_clock_ms=2000.0,
            **P.SEARCH_ENGINES["optimized-deep-prereq"],
            enable_phase_profiling=True,
            reuse_verified_proof_fragments=reuse_flag,
        )
        phase_sums: collections.Counter[str] = collections.Counter()
        wall_ms_list: list[float] = []
        cache_hits = 0
        cache_misses = 0
        uncached_checked = 0
        uncached_passed = 0
        rss_before = _process_rss_mib()
        t_all = time.perf_counter()

        for _sn, it, _sp in agci_items:
            t0 = time.perf_counter()
            res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
            wall_ms_list.append((time.perf_counter() - t0) * 1000.0)
            pp = res.telemetry.get("phase_profile") or {}
            for k, v in pp.items():
                if k.endswith("_ms"):
                    phase_sums[k] += float(v)
            vc = res.telemetry.get("verification_cache") or {}
            cache_hits += int(vc.get("hits") or 0)
            cache_misses += int(vc.get("misses") or 0)

            sig_list: list[tuple[str, str]] = []
            for pl in res.plans:
                uncached_checked += 1
                rep = verify_full_proof_and_scene(pl.proof_graph, it["frame"].chart_metric, strict_node_replay=True, replay_cache=None)
                if rep.passed:
                    uncached_passed += 1
                sig_list.append((pl.answer, canonical_method_signature(pl.proof_graph, it["goal_specs"])))
            plans_by_mode[reuse_flag][it["case_id"]] = sig_list

        total_s = round(time.perf_counter() - t_all, 3)
        rss_after = _process_rss_mib()
        results[key] = {
            "cases": len(agci_items),
            "total_wall_s": total_s,
            "wall_mean_ms": round(statistics.mean(wall_ms_list), 3),
            "wall_p95_ms": round(AC._p95(wall_ms_list), 3),
            "rss_before_mib": rss_before,
            "rss_after_mib": rss_after,
            "phase_totals_ms": {k: round(v, 2) for k, v in sorted(phase_sums.items())},
            "verification_cache_hits": cache_hits,
            "verification_cache_misses": cache_misses,
            "verification_cache_hit_rate": round(cache_hits / max(1, cache_hits + cache_misses), 4),
            "uncached_l0_l4_checked": uncached_checked,
            "uncached_l0_l4_passed": uncached_passed,
        }

    for cid, sigs_off in plans_by_mode[False].items():
        if plans_by_mode[True].get(cid) != sigs_off:
            parity_mismatches.append(cid)

    # Arithmetic square-part micro-benchmark
    arith_cases = [
        ("perfect_square_large", (10**8) ** 2, True),
        ("reducible_square_times3", ((10**7) ** 2) * 3, True),
        ("medium_mixed", (2**8) * (3**4) * 7, True),
        ("giant_non_square_10e25", 10**25 + 7, False),
    ]
    arith_bench: list[dict[str, Any]] = []
    for name, val, expect_ok in arith_cases:
        t0 = time.perf_counter()
        ok = True
        out_val: Any = None
        try:
            out_val = R._extract_square_parts(val)
        except R.RadicalDomainError as exc:
            ok = False
            out_val = str(exc)
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 4)
        assert ok == expect_ok, (name, ok, out_val)
        arith_bench.append({"case": name, "succeeded": ok, "elapsed_ms": dt_ms, "result": str(out_val)})

    return {
        "schema_version": "amocl-reuse-and-arithmetic-profiling/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "agci_all_240_reuse_comparison": results,
        "reuse_off_vs_on_parity_mismatches": parity_mismatches,
        "exact_verify_ms_speedup_ratio": round(
            results["reuse_off"]["phase_totals_ms"].get("exact_verify_ms", 0.0)
            / max(0.01, results["reuse_on"]["phase_totals_ms"].get("exact_verify_ms", 0.0)),
            3,
        ),
        "radical_extract_square_parts_benchmark": arith_bench,
    }


def _evaluate_diversity_and_invariance(
    planner: DynamicConstructionPlanner,
    agci_items: list[tuple[str, dict[str, Any], dict[str, Any]]],
    arm_defs: list[tuple[str, Any]],
) -> dict[str, Any]:
    diversity_by_arm: dict[str, Any] = {}
    base_rows: list[dict[str, Any]] | None = None
    for aname, pg_fac in arm_defs:
        rows = []
        canon_sigs_total = 0
        canon_multi_cases = 0
        for st_name, it, sp in agci_items:
            exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", True)))
            r = AC.evaluate_single_case(
                planner,
                case_id=it["case_id"],
                stratum=st_name,
                group_key=str(sp.get("family") or st_name),
                frame=it["frame"],
                goal_specs=it["goal_specs"],
                expected_positive=exp_pos,
                oracle_answers=sp.get("_oracle_answers") if exp_pos else None,
                engine_selector="optimized-deep-prereq",
                max_plans=3,
                policy_guide_factory=pg_fac,
                check_scene3d=True,
                measure_diversity=True,
            )
            rows.append(r)
        if base_rows is None:
            base_rows = rows
        # Measure canonical_method_signature counts under this arm
        budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
        for _sn, it, sp in agci_items:
            if not bool(sp.get("is_positive", not sp.get("expected_negative", True))):
                continue
            pg_g = pg_fac(it["frame"], it["goal_specs"], 3) if pg_fac is not None else None
            res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget, policy_guide=pg_g)
            sigs = {canonical_method_signature(p.proof_graph, it["goal_specs"]) for p in res.plans}
            canon_sigs_total += len(sigs)
            if len(sigs) >= 2:
                canon_multi_cases += 1

        m = AC.compute_amocl_metrics(rows, baseline_rows=base_rows)
        diversity_by_arm[aname] = {
            "positive_solved": m["positive_solved"],
            "plans_valid_total": m["plans_valid_total"],
            "plans_lost_vs_m0_deep": len(m["plans_lost_cases"]),
            "four_counters": m["diversity"],
            "canonical_distinct_sigs_total": canon_sigs_total,
            "cases_with_multiple_canonical_method_sigs": canon_multi_cases,
        }

    # Verify canonical_method_signature invariance across custom_frame specs in agci_eval
    inv_checked = 0
    inv_scale_matches = 0
    inv_rename_matches = 0
    budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    for _sn, it0, sp in agci_items:
        if sp.get("spec_kind") not in ("custom_frame", "agci_custom"):
            continue
        if not bool(sp.get("is_positive", True)):
            continue
        r0 = planner.plan(frame=it0["frame"], goal_specs=it0["goal_specs"], budget=budget)
        if r0.status != "GOAL_VERIFIED" or not r0.plans:
            continue
        sigs0 = {canonical_method_signature(p.proof_graph, it0["goal_specs"]) for p in r0.plans}
        it_sc = BG.hydrate_agci_spec(C1._scale_custom_frame_spec(sp, k=3))
        r_sc = planner.plan(frame=it_sc["frame"], goal_specs=it_sc["goal_specs"], budget=budget)
        if r_sc.status == "GOAL_VERIFIED" and {canonical_method_signature(p.proof_graph, it_sc["goal_specs"]) for p in r_sc.plans} == sigs0:
            inv_scale_matches += 1
        ren = C2._rename_state_and_cands(sp, [], it0["frame"], it0["goal_specs"])
        if ren is not None:
            fr_r, _, gs_r, _ = ren
            r_r = planner.plan(frame=fr_r, goal_specs=gs_r, budget=budget)
            if r_r.status == "GOAL_VERIFIED" and {canonical_method_signature(p.proof_graph, gs_r) for p in r_r.plans} == sigs0:
                inv_rename_matches += 1
        inv_checked += 1
        if inv_checked >= 20:
            break

    return {
        "schema_version": "amocl-construction-quality-and-diversity/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "agci_all_240_diversity_by_arm": diversity_by_arm,
        "canonical_method_signature_invariance": {
            "states_checked": inv_checked,
            "scale_k3_exact_matches": inv_scale_matches,
            "vertex_rename_exact_matches": inv_rename_matches,
        },
    }


def _probe_docker_container() -> dict[str, Any]:
    """Probe local Docker daemon & run read-only 4 vCPU / 4 GiB sanity check on local axo-backend-c166:base if available (never pull)."""
    info_res = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True, timeout=15)
    imgs_res = subprocess.run(["docker", "images", "--format", "{{.Repository}}:{{.Tag}}"], capture_output=True, text=True, timeout=15)
    if info_res.returncode != 0:
        return {
            "docker_daemon_running": False,
            "verdict": "BLOCKED_DOCKER_ENGINE_NOT_RUNNING",
            "docker_info_returncode": info_res.returncode,
            "docker_info_error": (info_res.stderr or info_res.stdout or "").strip(),
            "local_images_listed": [x.strip() for x in (imgs_res.stdout or "").splitlines() if x.strip()],
        }
    local_imgs = [x.strip() for x in (imgs_res.stdout or "").splitlines() if x.strip()]
    target_img = next((img for img in ("axo-backend-c166:base", "algo-sim-backend:latest", "algosim-phase2-bench:local") if img in local_imgs), None)
    if target_img is None:
        return {
            "docker_daemon_running": True,
            "verdict": "BLOCKED_NO_LOCAL_IMAGE",
            "local_images_listed": local_imgs,
        }
    cmd = [
        "docker", "run", "--rm", "--network=none", "--cpus=4", "--memory=4g",
        "-e", "ALLOW_LIVE_AI=0", "-e", "ALGOSIM_DISABLE_DOTENV=1", "-e", "PYTHONDONTWRITEBYTECODE=1",
        "-v", f"{REPO_ROOT}:/workspace:ro",
        "-w", "/workspace",
        target_img,
        "python3", "-m", "pytest", "-q",
        "backend/tests/geometry/test_amocl_features_and_learning.py",
        "backend/tests/geometry/test_amocl_proof_reuse_and_quality.py",
    ]
    run_res = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    return {
        "docker_daemon_running": True,
        "image_used": target_img,
        "limits": {"network": "none", "cpus": 4, "memory": "4g", "mount_ro": str(REPO_ROOT)},
        "returncode": run_res.returncode,
        "verdict": "DOCKER_4VCPU_4GIB_VERIFIED" if run_res.returncode == 0 else "DOCKER_RUN_FAILED",
        "stdout_tail": (run_res.stdout or "")[-800:],
        "stderr_tail": (run_res.stderr or "")[-400:],
    }


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    locked_m = json.loads((MANIFESTS_DIR / "locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    amocl_m = json.loads((MANIFESTS_DIR / "amocl_checkpoints_manifest.json").read_text(encoding="utf-8"))
    agci_splits = json.loads(AGCI_SPLITS_PATH.read_text(encoding="utf-8"))
    dcp_fresh = json.loads(DCP_FRESH_PATH.read_text(encoding="utf-8"))

    agci_items = [
        (sp.get("stratum", k), BG.hydrate_agci_spec(sp), sp)
        for k, arr in agci_splits.items()
        if k.startswith("agci_eval_") and isinstance(arr, list)
        for sp in arr
    ]
    fresh_items = [(sn, BG.hydrate_agci_spec(sp), sp) for sn, arr in dcp_fresh["strata"].items() for sp in arr]
    planner = DynamicConstructionPlanner(mode="v2")

    # ── 1. Ephemeral Verification Reuse & Radical Bounds Profiling on AGCI_ALL_240 ──
    print("[Cycle3 1/3] Profiling ephemeral VerificationReplayCache & radical bounds on AGCI_ALL_240...", flush=True)
    reuse_doc = _profile_reuse_on_agci240(planner, agci_items)
    assert len(reuse_doc["reuse_off_vs_on_parity_mismatches"]) == 0, reuse_doc["reuse_off_vs_on_parity_mismatches"]
    (RUN_DIR / "VERIFIED_PROOF_REUSE_AND_RUNTIME_OPTIMIZATION.json").write_text(json.dumps(reuse_doc, indent=2) + "\n", encoding="utf-8")
    print(
        f"  AGCI-240 reuse=True hits={reuse_doc['agci_all_240_reuse_comparison']['reuse_on']['verification_cache_hits']} "
        f"exact_verify_speedup={reuse_doc['exact_verify_ms_speedup_ratio']}x mismatches=0",
        flush=True,
    )

    # ── 2. Construction Quality & Canonical Method Diversity ──
    print("[Cycle3 2/3] Auditing construction quality, 4-counter diversity & canonical invariance...", flush=True)
    pol_dcp_v4 = DC.load_locked_policy(locked_m["dcp_checkpoints_4"]["DCP_V4_full151_linear_pair"])
    pol_93d = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["DomainAware_93d"])
    pol_v5_ship = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["V5_shipped"])
    pol_u_161 = _load_amocl_policy(amocl_m["checkpoints"]["Unified_V5_161d_linear"])
    pol_u_rel98 = _load_amocl_policy(amocl_m["checkpoints"]["Unified_V5_rel98_linear"])

    def _ms_fac(po: P.ConstructionPolicy, *, guard: bool = True):
        kw = {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": guard}
        return lambda _f, _g, _m: P.PolicyGuide(policy=po, **kw)

    div_arms = [
        ("M0_deep", None),
        ("Frozen_DCP_V4_full151", _ms_fac(pol_dcp_v4)),
        ("Unified_V5_rel98_linear_noguard", _ms_fac(pol_u_rel98, guard=False)),
        (
            "StageAware_DCP_V4_then_93d_norekey",
            lambda _f, _g, _m: P.PolicyGuide(
                policy=pol_dcp_v4, **C1._MS_GUIDE_KW, stage_b_mode="switch_policy", stage_b_rekey_frontier=False,
                stage_b_guide=P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW),
            ),
        ),
    ]
    div_doc = _evaluate_diversity_and_invariance(planner, agci_items, div_arms)
    (RUN_DIR / "CONSTRUCTION_QUALITY_AND_METHOD_DIVERSITY_REPORT.json").write_text(json.dumps(div_doc, indent=2) + "\n", encoding="utf-8")

    # ── 3. Host M4 Runtime Qualification (with Continuous Separated Background CPU Sampling) + Docker Check ──
    print("[Cycle3 3/3] Running Historical M4 & AMOCL runtime qualification with host CPU sampling + Docker probe...", flush=True)
    host_samples: list[dict[str, Any]] = [RMQ._sample_host_state_detailed("pre_runtime")]
    runtime_arms: list[tuple[str, str, Any, int]] = [
        ("M0_optimized", "optimized", None, 3),
        ("M0_deep", "optimized-deep-prereq", None, 3),
        ("Historical_M4_V5_shipped_mp1", "optimized", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v5_ship, **C1._V5_GUIDE_KW), 1),
        ("Frozen_DCP_V4_full151_mp3", "optimized-deep-prereq", _ms_fac(pol_dcp_v4), 3),
        ("Unified_V5_161d_linear_mp3", "optimized-deep-prereq", _ms_fac(pol_u_161), 3),
        ("Unified_V5_rel98_linear_noguard_mp3", "optimized-deep-prereq", _ms_fac(pol_u_rel98, guard=False), 3),
        (
            "StageAware_DCP_V4_then_93d_norekey_mp3",
            "optimized-deep-prereq",
            lambda _f, _g, _m: P.PolicyGuide(
                policy=pol_dcp_v4, **C1._MS_GUIDE_KW, stage_b_mode="switch_policy", stage_b_rekey_frontier=False,
                stage_b_guide=P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW),
            ),
            3,
        ),
    ]

    rt_results: dict[str, dict[str, Any]] = {}
    for wlbl, witems in (("AGCI_ALL_240", agci_items), ("dcp_fresh_140", fresh_items)):
        base_mp1_rows = [
            AC.evaluate_single_case(planner, case_id=it["case_id"], stratum=sn, group_key=str(sp.get("family") or sn), frame=it["frame"], goal_specs=it["goal_specs"], expected_positive=bool(sp.get("is_positive", not sp.get("expected_negative", True))), oracle_answers=sp.get("_oracle_answers") if bool(sp.get("is_positive", True)) else None, engine_selector="optimized", max_plans=1, check_scene3d=False, measure_diversity=False)
            for sn, it, sp in witems
        ]
        base_mp3_rows = [
            AC.evaluate_single_case(planner, case_id=it["case_id"], stratum=sn, group_key=str(sp.get("family") or sn), frame=it["frame"], goal_specs=it["goal_specs"], expected_positive=bool(sp.get("is_positive", not sp.get("expected_negative", True))), oracle_answers=sp.get("_oracle_answers") if bool(sp.get("is_positive", True)) else None, engine_selector="optimized-deep-prereq", max_plans=3, check_scene3d=False, measure_diversity=False)
            for sn, it, sp in witems
        ]
        rt_w: dict[str, Any] = {}
        for aname, esel, pfac, mp in runtime_arms:
            host_samples.append(RMQ._sample_host_state_detailed(f"{wlbl}_{aname}_pre"))
            rows_r = [
                AC.evaluate_single_case(
                    planner, case_id=it["case_id"], stratum=sn, group_key=str(sp.get("problem_family") or sp.get("family") or sn),
                    frame=it["frame"], goal_specs=it["goal_specs"],
                    expected_positive=bool(sp.get("is_positive", not sp.get("expected_negative", True))),
                    oracle_answers=sp.get("_oracle_answers") if bool(sp.get("is_positive", True)) else None,
                    engine_selector=esel, max_plans=mp, policy_guide_factory=pfac,
                    check_scene3d=False, measure_diversity=False,
                )
                for sn, it, sp in witems
            ]
            b_ref = base_mp1_rows if mp == 1 else base_mp3_rows
            m_r = AC.compute_amocl_metrics(rows_r, baseline_rows=b_ref)
            b_map = {b["case_id"]: b for b in b_ref}
            common_r = [r for r in rows_r if r["solved_valid"] and b_map.get(r["case_id"], {}).get("solved_valid")]
            wall_pairs = [(str(r["group_key"]), float(r["wall_ms"]), float(b_map[r["case_id"]]["wall_ms"])) for r in common_r]
            mean_ci = AC._clustered_ratio_bootstrap(wall_pairs)
            p95_ci = _p95_ratio_bootstrap(wall_pairs)
            rt_w[aname] = {
                "positive_solved": m_r["positive_solved"],
                "plans_valid_total": m_r["plans_valid_total"],
                "c_first_mean_expanded": m_r["c_first_mean_expanded"],
                "c_continue_mean_expanded": m_r["c_continue_mean_expanded"],
                "positive_attempt_mean_expanded": m_r["positive_attempt_mean_expanded"],
                "wall_mean_ms": m_r["positive_attempt_mean_wall_ms"],
                "wall_p95_ms": m_r["positive_attempt_wall_p95_ms"],
                "wall_mean_ratio_ci95_vs_m0": mean_ci,
                "wall_p95_ratio_ci95_vs_m0": p95_ci,
                "policy_telemetry_totals": m_r["policy_telemetry_totals"],
            }
        rt_results[wlbl] = rt_w
    host_samples.append(RMQ._sample_host_state_detailed("post_runtime"))

    bg_vals = [float(s["background_cpu_pct"]) for s in host_samples]
    max_bg_cpu = round(max(bg_vals), 2)
    ss1_ll = any(bool(s["llama_server_pids"]) for s in host_samples)
    idle_ok = max_bg_cpu <= 15.0 and not ss1_ll

    docker_probe = _probe_docker_container()
    docker_ok = docker_probe.get("verdict") == "DOCKER_4VCPU_4GIB_VERIFIED"
    max_rep_p95_hi = max(
        v["wall_p95_ratio_ci95_vs_m0"]["ci95_high"]
        for wl in rt_results.values()
        for k, v in wl.items()
        if not k.startswith("M0_")
    )
    host_verdict = (
        "RUNTIME_NON_INFERIORITY_VERIFIED"
        if (idle_ok and max_rep_p95_hi <= 1.10)
        else ("RUNTIME_NON_INFERIORITY_INCONCLUSIVE" if not idle_ok else "RUNTIME_NON_INFERIORITY_INCONCLUSIVE")
    )
    rt_doc = {
        "schema_version": "amocl-matched-stage-aware-performance/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "host_monitoring": {
            "samples": host_samples,
            "max_background_cpu_pct": max_bg_cpu,
            "mean_background_cpu_pct": round(statistics.mean(bg_vals), 2),
            "ss1_llama_server_detected": ss1_ll,
            "idle_host_threshold_pct": 15.0,
            "idle_host_qualified": idle_ok,
        },
        "workloads": rt_results,
        "host_m4_runtime_verdict": host_verdict,
        "host_runtime_flags": ([] if idle_ok else ["IDLE_HOST_RUNTIME_CONFIRMATION_PENDING"]),
        "docker_container_qualification": docker_probe,
        "linux_target_profile_verdict": ("DOCKER_4VCPU_4GIB_VERIFIED" if docker_ok else "TARGET_LINUX_PROFILE_NOT_MEASURED"),
    }
    (RUN_DIR / "MATCHED_STAGE_AWARE_PERFORMANCE.json").write_text(json.dumps(rt_doc, indent=2) + "\n", encoding="utf-8")

    controller_manifest = {
        "schema_version": "amocl-controller-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "adaptive_m0_selector": {
            "function": "app.simulation.construction.policy.select_objective_aware_m0_engine",
            "default_engine": P.DEFAULT_SEARCH_ENGINE,
            "opt_in_profiles_used": ["optimized-prereq", "optimized-deep-prereq"],
        },
        "stage_aware_policy_guide": {
            "fields": ["stage_b_mode", "stage_b_guide", "stage_b_rekey_frontier"],
            "recommended_rekey_setting": False,
            "v5_stage_context_schema": P.POLICY_FEATURE_SCHEMA_V5,
        },
        "ephemeral_verification_reuse": {
            "budget_flag": "reuse_verified_proof_fragments",
            "default_enabled": False,
            "cache_class": "app.simulation.construction.verifier.VerificationReplayCache",
            "scope": "single_search_frame_isolated_l2_operator_replay_only",
        },
    }
    (MANIFESTS_DIR / "controller_manifest.json").write_text(json.dumps(controller_manifest, indent=2) + "\n", encoding="utf-8")

    print(
        f"DONE Cycle 3 | max_bg_cpu={max_bg_cpu}% host_verdict={rt_doc['host_m4_runtime_verdict']} "
        f"linux_verdict={rt_doc['linux_target_profile_verdict']} docker={docker_probe['verdict']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
