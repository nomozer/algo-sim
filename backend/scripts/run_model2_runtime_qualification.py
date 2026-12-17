# -*- coding: utf-8 -*-
"""Cycle 3 Step 1: Controlled Runtime Qualification, Host-CPU Attribution & Product-Path Benchmark.

Reuses locked helpers from `run_adaptive_matched_eval`, `run_closed_loop_matched_eval`,
and `run_model2_qualification_cycle0_1`. Executes offline (`ALLOW_LIVE_AI=0`) without mutating
prior frozen runs or `MAIN`/`SS1_WT`:
  - Separates non-benchmark background host CPU from benchmark CPU via 1.5s two-snapshot
    PowerShell `Get-Process` delta alongside `Win32_Processor.LoadPercentage` and free RAM.
  - Evaluates 5 canonical arms (`M0_base`, `Arm_A_V5_shipped`, `Arm_B_V5_OptionC_OptionB`,
    `Arm_C_MS_V1_scoped_OptionB`, `Arm_D_93d_scoped_OptionB_cap8`) across 1 warmup + 5
    interleaved balanced rounds on all 6 cohorts at `mp=1` and `mp=3` (`optimized-s2`).
  - Runs 3 interleaved complete-bundle rounds on `ad_fresh_representative` & `Prospective_75`.
  - Verifies actual env-wired product runtime (`plan_for_advisor_mode`) under `SEARCH_ENGINES["optimized"]`.
  - Runs 3 interleaved rounds of actual product-path text-origin frozen `TypedFactNext` route
    (`adapter4_route.run_typed_fact_next_v2_route`) separating parser, Hybrid route, and Dynamic/M2.
  - Runs isolated child subprocess resource & lifecycle probes (`--probe-arm`) using actual
    product `plan_for_advisor_mode` profiles (`off`, `v5_shipped`, `ms_v1_scoped`, `domain_aware_93d_scoped_cap8`).
  - Evaluates exact preregistered M1-M6 gates (`<= 1.05` representative, `<= 1.10` critical),
    writes `prose_margin_correction_receipt.json`, `CONTROLLED_RUNTIME_QUALIFICATION.json`,
    `runtime_qual_per_case_summary.json`, and raw data under `D:\\tmp\\axo-session2-runtime-qualification\\`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

import argparse
from datetime import datetime, timezone
import hashlib
import json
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
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["PYTHONUTF8"] = "1"
sys.dont_write_bytecode = True

BASE_CLEAN_ENV: dict[str, str] = {
    k: v
    for k, v in os.environ.items()
    if k not in (
        "AXO_DYNAMIC_CONSTRUCTION_MODE",
        "AXO_MODEL2_ADVISOR_MODE",
        "AXO_MODEL2_POLICY_PROFILE",
        "AXO_MODEL2_POLICY_PATH",
        "AXO_MODEL2_POLICY_SHA256",
        "AXO_MODEL2_POLICY_BETA",
        "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY",
        "AXO_MODEL2_POLICY_STALL_EXPANSIONS",
        "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS",
        "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
        "AXO_MODEL2_POLICY_RESTART",
        "AXO_CONSTRUCTION_EXECUTION",
        "AXO_CONSTRUCTION_SEARCH_ENGINE",
    )
}

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.ai import adapter4_route  # noqa: E402
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction import integration as ITG  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from harness import quality_and_scene3d as QS  # noqa: E402
import run_adaptive_matched_eval as AM  # noqa: E402
import run_closed_loop_matched_eval as CM  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
import run_model2_qualification_cycle0_1 as C01  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"model2-integration-runtime-qualification", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = resolve_script_input(f"model2-integration-runtime-qualification", "manifests", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
RECEIPTS_DIR = RUN_DIR / "receipts"
TMP_QUAL_DIR = Path(r"D:\tmp\axo-session2-runtime-qualification")
RAW_OUT_PATH = TMP_QUAL_DIR / "matched_runtime_qual_raw.json"
PER_CASE_SUMMARY_PATH = RECEIPTS_DIR / "runtime_qual_per_case_summary.json"
PROSE_CORRECTION_PATH = RECEIPTS_DIR / "prose_margin_correction_receipt.json"
QUAL_OUT_PATH = RUN_DIR / "CONTROLLED_RUNTIME_QUALIFICATION.json"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _percentile(vals: list[float], pct: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    if len(s) == 1:
        return s[0]
    k = (len(s) - 1) * (pct / 100.0)
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] * (c - k) + s[c] * (k - f)


def _sample_host_state_detailed(checkpoint: str) -> dict[str, Any]:
    """Sample total Win32 LoadPercentage AND separated non-benchmark background CPU via 1.5s process delta."""
    bench_pid = os.getpid()
    ps_script = f"""
$benchPid = {bench_pid}
$excludeIds = @($benchPid, $PID)
try {{
  $children = Get-CimInstance Win32_Process -Filter "ParentProcessId = $benchPid" -ErrorAction SilentlyContinue | ForEach-Object {{ $_.ProcessId }}
  if ($children) {{ $excludeIds += $children }}
}} catch {{}}
$p1 = @{{}}
Get-Process -ErrorAction SilentlyContinue | ForEach-Object {{
  if (($excludeIds -notcontains $_.Id) -and ($null -ne $_.CPU)) {{
    $p1[$_.Id] = @{{ Name = $_.ProcessName; CPU = [double]$_.CPU }}
  }}
}}
$sw = [Diagnostics.Stopwatch]::StartNew()
Start-Sleep -Milliseconds 1500
$sw.Stop()
$elapsedS = [Math]::Max(0.1, $sw.Elapsed.TotalSeconds)
$deltaList = @()
$bgCpuS = 0.0
Get-Process -ErrorAction SilentlyContinue | ForEach-Object {{
  if (($excludeIds -notcontains $_.Id) -and ($null -ne $_.CPU) -and $p1.ContainsKey($_.Id)) {{
    $prev = $p1[$_.Id]
    $d = [double]$_.CPU - [double]$prev.CPU
    if ($d -gt 0.0) {{
      $bgCpuS += $d
      $deltaList += [pscustomobject]@{{ name = $_.ProcessName; pid = $_.Id; delta_cpu_s = [Math]::Round($d, 4) }}
    }}
  }}
}}
$logical = [int]$env:NUMBER_OF_PROCESSORS
if ($logical -le 0) {{ $logical = 1 }}
$bgPct = ($bgCpuS / ($logical * $elapsedS)) * 100.0
$os = Get-CimInstance Win32_OperatingSystem
$cpu = Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average
$ll = @(Get-Process -Name 'llama-server' -ErrorAction SilentlyContinue | ForEach-Object {{ $_.Id }})
$py = @(Get-Process -Name 'python*','py*' -ErrorAction SilentlyContinue | ForEach-Object {{ $_.Id }})
$topConsumers = @($deltaList | Sort-Object -Property delta_cpu_s -Descending | Select-Object -First 5)
[pscustomobject]@{{
  elapsed_s = [Math]::Round($elapsedS, 3)
  logical_cores = $logical
  background_cpu_s = [Math]::Round($bgCpuS, 4)
  background_cpu_pct = [Math]::Round($bgPct, 2)
  total_cpu_load_pct = [Math]::Round([double]$cpu.Average, 2)
  free_ram_gb = [Math]::Round($os.FreePhysicalMemory / 1048576.0, 3)
  total_ram_gb = [Math]::Round($os.TotalVisibleMemorySize / 1048576.0, 3)
  llama_server_pids = $ll
  python_proc_count = $py.Count
  top_background_consumers = $topConsumers
}} | ConvertTo-Json -Compress -Depth 4
"""
    t0 = time.perf_counter()
    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    data = json.loads((res.stdout or "{}").strip() or "{}")
    ll = data.get("llama_server_pids") or []
    ll_list = [ll] if isinstance(ll, int) else [int(x) for x in ll]
    top_cons = data.get("top_background_consumers") or []
    if isinstance(top_cons, dict):
        top_cons = [top_cons]
    return {
        "checkpoint": checkpoint,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "sample_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "window_elapsed_s": float(data.get("elapsed_s", 1.5)),
        "logical_cores": int(data.get("logical_cores", 1)),
        "background_cpu_s": float(data.get("background_cpu_s", 0.0)),
        "background_cpu_pct": float(data.get("background_cpu_pct", 100.0)),
        "total_cpu_load_pct": float(data.get("total_cpu_load_pct", 100.0)),
        "free_ram_gb": float(data.get("free_ram_gb", 0.0)),
        "total_ram_gb": float(data.get("total_ram_gb", 0.0)),
        "python_proc_count": int(data.get("python_proc_count", 0)),
        "llama_server_pids": ll_list,
        "top_background_consumers": top_cons,
    }


def _restore_clean_env() -> None:
    for k in list(os.environ.keys()):
        if k.startswith("AXO_"):
            os.environ.pop(k, None)
    os.environ.update(BASE_CLEAN_ENV)


def _load_normalized_cohorts() -> dict[str, list[dict[str, Any]]]:
    cohorts = C01._load_all_eval_cohorts()
    fresh_splits = json.loads(C01.FRESH_SPLITS_PATH.read_text(encoding="utf-8"))
    wc_lookup: dict[str, str] = {}
    st_lookup: dict[str, str] = {}
    for cname in ("ad_fresh_representative", "ad_fresh_hard", "ad_fresh_structural_holdout"):
        for sp, it in zip(fresh_splits[cname], cohorts[cname]):
            cid = it["case_id"]
            wc_lookup[cid] = str(sp.get("workload_class", cname))
            st_lookup[cid] = str(sp.get("stratum", cname))
    out: dict[str, list[dict[str, Any]]] = {}
    for cname, items in cohorts.items():
        norm_items: list[dict[str, Any]] = []
        for it in items:
            cid = it["case_id"]
            norm = dict(it)
            norm["family"] = str(it.get("family") or cname)
            norm["stratum"] = st_lookup.get(cid, str(it.get("stratum") or cname))
            norm["workload_class"] = wc_lookup.get(cid, str(it.get("workload_class") or cname))
            norm["expected_positive"] = bool(it.get("expected_positive", True))
            norm["is_multigoal"] = len(it["goal_specs"]) >= 2
            norm_items.append(norm)
        out[cname] = norm_items
    return out


def _apply_arm_env(arm: dict[str, Any], *, search_engine: str = "optimized-s2") -> None:
    _restore_clean_env()
    os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = search_engine
    if arm["env_mode"] == "off":
        os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"
        return
    os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"
    if arm["env_mode"] == "profile":
        os.environ["AXO_MODEL2_POLICY_PROFILE"] = arm["profile_id"]
        if arm.get("artifact_path") and arm.get("artifact_sha256"):
            os.environ["AXO_MODEL2_POLICY_PATH"] = str(arm["artifact_path"])
            os.environ["AXO_MODEL2_POLICY_SHA256"] = str(arm["artifact_sha256"])
    elif arm["env_mode"] == "custom_v5_optC":
        os.environ["AXO_MODEL2_POLICY_PROFILE"] = "v5_shipped"


def _build_arms(eff_manifest: dict[str, Any], artifacts: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any | None]]:
    pol_v5 = P.load_policy_artifact(Path(artifacts["V5"]["path"]), expected_sha256=artifacts["V5"]["sha256"])
    pol_ms = P.load_policy_artifact(Path(artifacts["MS_V1"]["path"]), expected_sha256=artifacts["MS_V1"]["sha256"])
    pol_93d = P.load_policy_artifact(Path(artifacts["DomainAware_93d"]["path"]), expected_sha256=artifacts["DomainAware_93d"]["sha256"])

    v5_spec = eff_manifest["default_shipped_profile"]
    ms_spec = eff_manifest["recommended_opt_in_profile"]
    d93_spec = eff_manifest["backup_opt_in_profile"]

    v5_optc_gkw = {
        **{k: v for k, v in ms_spec["guide_kw"].items() if k not in ("mixed_domain_mode", "enforce_trained_domain_guard")},
        "mixed_domain_mode": "permissive_legacy",
    }

    arms: list[dict[str, Any]] = [
        {
            "arm_id": "M0_base",
            "env_mode": "off",
            "profile_id": "off",
            "artifact_id": None,
            "guide_kw": {},
            "budget_kw": {"preserve_multigoal_focus_across_plans": False},
        },
        {
            "arm_id": "Arm_A_V5_shipped",
            "env_mode": "profile",
            "profile_id": v5_spec["profile_id"],
            "artifact_id": "V5",
            "guide_kw": dict(v5_spec["guide_kw"]),
            "budget_kw": dict(v5_spec["budget_kw"]),
        },
        {
            "arm_id": "Arm_B_V5_OptionC_OptionB",
            "env_mode": "custom_v5_optC",
            "profile_id": "v5_optC_ablation",
            "artifact_id": "V5",
            "guide_kw": v5_optc_gkw,
            "budget_kw": {"preserve_multigoal_focus_across_plans": True},
        },
        {
            "arm_id": "Arm_C_MS_V1_scoped_OptionB",
            "env_mode": "profile",
            "profile_id": ms_spec["profile_id"],
            "artifact_id": "MS_V1",
            "guide_kw": dict(ms_spec["guide_kw"]),
            "budget_kw": dict(ms_spec["budget_kw"]),
        },
        {
            "arm_id": "Arm_D_93d_scoped_OptionB_cap8",
            "env_mode": "profile",
            "profile_id": d93_spec["profile_id"],
            "artifact_id": "DomainAware_93d",
            "artifact_path": artifacts["DomainAware_93d"]["path"],
            "artifact_sha256": artifacts["DomainAware_93d"]["sha256"],
            "guide_kw": dict(d93_spec["guide_kw"]),
            "budget_kw": dict(d93_spec["budget_kw"]),
        },
    ]
    pol_by_arm: dict[str, Any | None] = {
        "M0_base": None,
        "Arm_A_V5_shipped": pol_v5,
        "Arm_B_V5_OptionC_OptionB": pol_v5,
        "Arm_C_MS_V1_scoped_OptionB": pol_ms,
        "Arm_D_93d_scoped_OptionB_cap8": pol_93d,
    }
    return arms, pol_by_arm


def _run_subprocess_probe(arm_id: str) -> int:
    """Measure fresh process load, RSS, CPU, lifecycle/cache isolation, and bundle latency via actual product `plan_for_advisor_mode`."""
    eff_manifest = json.loads((MANIFESTS_DIR / "effective_candidate_manifest.json").read_text(encoding="utf-8"))
    baseline_rec = json.loads((RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").read_text(encoding="utf-8"))
    arms, _ = _build_arms(eff_manifest, baseline_rec["preserved_policy_artifacts"])
    arm = next(a for a in arms if a["arm_id"] == arm_id)
    cohorts = _load_normalized_cohorts()
    items = cohorts["ad_fresh_representative"]

    _apply_arm_env(arm, search_engine="optimized-s2")
    advisor_mode = "off" if arm["env_mode"] == "off" else "trained_policy"
    try:
        planner = DynamicConstructionPlanner(mode="v2")
        if hasattr(P._load_pinned_policy, "cache_clear"):
            P._load_pinned_policy.cache_clear()
        rss_before_load = EV._win32_peak_rss_mb()
        t_load0 = time.perf_counter()
        if arm["env_mode"] == "profile":
            guide, reason = P.policy_guide_from_env()
        elif arm["env_mode"] == "off":
            guide, reason = None, None
        else:
            guide = P.PolicyGuide(
                policy=P.load_policy_artifact(Path(baseline_rec["preserved_policy_artifacts"]["V5"]["path"])),
                **arm["guide_kw"],
            )
            reason = None
        model_load_ms = (time.perf_counter() - t_load0) * 1000.0
        rss_after_load = EV._win32_peak_rss_mb()

        plain_budget_kw = {
            "max_depth": 8,
            "max_expanded_states": 250,
            "max_candidate_operators": 600,
            "max_wall_clock_ms": 2000.0,
        }
        custom_budget_kw = {
            **plain_budget_kw,
            **P.OPTIMIZED_S2_SEARCH_FLAGS,
            **arm["budget_kw"],
        }
        # Warmup outside timed resource probe
        for it in items[:5]:
            if arm["env_mode"] in ("profile", "off"):
                b1 = SearchBudget(max_plans=1, **plain_budget_kw)
                P.plan_for_advisor_mode(planner, advisor_mode, frame=it["frame"], goal_specs=it["goal_specs"], budget=b1)
            else:
                b1 = SearchBudget(max_plans=1, **custom_budget_kw)
                P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=b1)

        cpu0 = time.process_time()
        w0 = time.perf_counter()
        rss_series: list[float] = []
        tot_plans = solved = bundle_bytes_tot = 0
        bundle_wall_ms = 0.0
        last_model2_tel: dict[str, Any] = {}
        for idx, it in enumerate(items):
            if arm["env_mode"] in ("profile", "off"):
                b3 = SearchBudget(max_plans=3, **plain_budget_kw)
                res = P.plan_for_advisor_mode(planner, advisor_mode, frame=it["frame"], goal_specs=it["goal_specs"], budget=b3)
            else:
                b3 = SearchBudget(max_plans=3, **custom_budget_kw)
                res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=b3)
            tel = res.telemetry or {}
            if "model2_policy" in tel:
                last_model2_tel = tel["model2_policy"]
            if res.status == "GOAL_VERIFIED" and it["expected_positive"]:
                solved += 1
            pls = res.plans or ()
            tot_plans += len(pls)
            if pls:
                tb0 = time.perf_counter()
                bnd = PA.compile_multiplan_scene3d_bundle(it["frame"], pls)
                raw = json.dumps(bnd, ensure_ascii=False).encode("utf-8")
                bundle_wall_ms += (time.perf_counter() - tb0) * 1000.0
                bundle_bytes_tot += len(raw)
            if idx in (0, 24, 49, 74, 99):
                rss_series.append(round(EV._win32_peak_rss_mb(), 2))

        wall_ms = (time.perf_counter() - w0) * 1000.0
        cpu_ms = (time.process_time() - cpu0) * 1000.0
        peak_rss_mb = EV._win32_peak_rss_mb()

        payload = {
            "arm_id": arm_id,
            "profile_id": arm["profile_id"],
            "load_failure_reason": reason,
            "cases": len(items),
            "solved_positives": solved,
            "total_plans_mp3": tot_plans,
            "artifact_sha256": last_model2_tel.get("artifact_sha256"),
            "feature_schema": last_model2_tel.get("feature_schema"),
            "fallback_classification_last_case": last_model2_tel.get("fallback_classification"),
            "model_load_ms": round(model_load_ms, 3),
            "rss_before_load_mb": round(rss_before_load, 2),
            "rss_after_load_mb": round(rss_after_load, 2),
            "rss_quarter_samples_mb": rss_series,
            "peak_rss_mb": round(peak_rss_mb, 2),
            "rss_growth_during_100_cases_mb": round((rss_series[-1] - rss_series[0]) if rss_series else 0.0, 2),
            "wall_ms": round(wall_ms, 2),
            "bundle_and_json_ms": round(bundle_wall_ms, 2),
            "total_bundle_json_bytes": bundle_bytes_tot,
            "process_cpu_time_ms": round(cpu_ms, 2),
            "cases_per_sec": round(len(items) / (wall_ms / 1000.0), 3) if wall_ms > 0 else 0.0,
            "plans_per_sec": round(tot_plans / (wall_ms / 1000.0), 3) if wall_ms > 0 else 0.0,
        }
        print(json.dumps(payload), flush=True)
    finally:
        _restore_clean_env()
    return 0


def _compare_pair_with_exact_p(rows_arm: list[dict[str, Any]], rows_ref: list[dict[str, Any]], *, seed_base: int) -> dict[str, Any]:
    res = CM._compare_pair(rows_arm, rows_ref, seed_base=seed_base)
    for k in ("first_plan_expansions", "total_expansions"):
        blk = res.get(k)
        if isinstance(blk, dict) and "wins" in blk and "losses" in blk:
            ex = C01._exact_two_sided_sign_p(int(blk["wins"]), int(blk["losses"]))
            blk["sign_test_p_scientific"] = ex["p_scientific"]
    return res


def _run_product_engine_wiring_parity(
    planner: DynamicConstructionPlanner,
    cohorts: dict[str, list[dict[str, Any]]],
    arms: list[dict[str, Any]],
) -> dict[str, Any]:
    """Run actual product `plan_for_advisor_mode` under SEARCH_ENGINES['optimized'] (mp=3) across opt-in profiles."""
    out: dict[str, Any] = {}
    ef = P.SEARCH_ENGINES["optimized"]
    for cname in ("ad_fresh_representative", "Prospective_75"):
        out[cname] = {}
        for arm in arms:
            if arm["env_mode"] not in ("off", "profile"):
                continue
            aid = arm["arm_id"]
            advisor_mode = "off" if arm["env_mode"] == "off" else "trained_policy"
            _apply_arm_env(arm, search_engine="optimized")
            try:
                prows = []
                for it in cohorts[cname]:
                    budget = SearchBudget(
                        max_plans=3,
                        max_depth=8,
                        max_expanded_states=250,
                        max_candidate_operators=600,
                        max_wall_clock_ms=2000.0,
                    )
                    t0 = time.perf_counter()
                    res = P.plan_for_advisor_mode(planner, advisor_mode, frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
                    wall_ms = (time.perf_counter() - t0) * 1000.0
                    tel = res.telemetry or {}
                    pg_tel = tel.get("policy_guidance") or (tel.get("policy_fallback") or {}).get("guide") or {}
                    m2 = tel.get("model2_policy") or {}
                    fp_ms = float(tel["first_plan_elapsed_ms"]) if tel.get("first_plan_elapsed_ms") is not None else float(tel.get("search_ms") or wall_ms)
                    full_ms = float(tel.get("search_ms") or wall_ms)
                    pls = res.plans or ()
                    ok = (res.status == "GOAL_VERIFIED")
                    exp_pos = bool(it["expected_positive"])
                    prows.append({
                        "case_id": it["case_id"],
                        "wall_ms": wall_ms,
                        "fp_ms": fp_ms,
                        "full_ms": full_ms,
                        "median_wall_ms": wall_ms,
                        "median_fp_ms": fp_ms,
                        "median_full_ms": full_ms,
                        "solved": ok,
                        "expected_positive": exp_pos,
                        "is_multigoal": it["is_multigoal"],
                        "refused_correctly": (not exp_pos) and (not ok),
                        "wrong_served": (not exp_pos) and ok,
                        "false_refusal": exp_pos and (not ok),
                        "plans_verified": len(pls),
                        "first_plan_expanded_states": int(tel["first_plan_expanded_states"]) if tel.get("first_plan_expanded_states") is not None else int(tel.get("expanded_states") or 0),
                        "total_expanded_states": int(tel.get("expanded_states") or 0),
                        "first_plan_cand_ops": int(tel["first_plan_candidate_operators_evaluated"]) if tel.get("first_plan_candidate_operators_evaluated") is not None else int(tel.get("candidate_operators_evaluated") or 0),
                        "total_cand_ops": int(tel.get("candidate_operators_evaluated") or 0),
                        "cand_ops_before_p1": int(tel.get("candidate_operators_evaluated_before_first_plan") or 0),
                        "cand_ops_after_p1": int(tel.get("candidate_operators_evaluated_after_first_plan") or 0),
                        "construction_step_count": len(pls[0].presentation_graph.steps) if (ok and pls) else 0,
                        "policy_calls": int(pg_tel.get("calls") or m2.get("policy_calls") or 0),
                        "policy_calls_before_p1": int(tel.get("policy_calls_before_first_plan") or m2.get("policy_calls_before_first_plan") or 0),
                        "policy_calls_after_p1": int(tel.get("policy_calls_after_first_plan") or m2.get("policy_calls_after_first_plan") or 0),
                        "policy_skips": int(pg_tel.get("skipped_calls") or m2.get("policy_skipped_calls") or 0),
                        "policy_skips_before_p1": int(tel.get("policy_skipped_calls_before_first_plan") or 0),
                        "policy_skips_after_p1": int(tel.get("policy_skipped_calls_after_first_plan") or 0),
                        "skip_reasons": {str(k): int(v) for k, v in (pg_tel.get("skip_reasons") or m2.get("skip_reasons") or {}).items()},
                        "fallback_triggered": bool((tel.get("policy_fallback") or {}).get("fallback_triggered", False)),
                        "first_plan_verification_ms": round(float(tel.get("first_plan_verification_ms") or 0.0), 4),
                        "post_first_plan_search_ms": round(float(tel.get("post_first_plan_search_ms") or 0.0), 4),
                        "gate_ms": float(pg_tel.get("gate_ms_total") or 0.0),
                        "feature_ms": float(pg_tel.get("feature_ms_total") or 0.0),
                        "inference_ms": float(pg_tel.get("inference_ms_total") or 0.0),
                        "fused_ms": float(pg_tel.get("fused_extract_and_score_ms_total") or 0.0),
                        "policy_total_ms": float(pg_tel.get("total_ms") or 0.0),
                        "profile": m2.get("profile"),
                        "artifact_sha256": m2.get("artifact_sha256"),
                    })
                s = AM._summarize_arm_cohort(prows)
                s["profiles_observed"] = sorted({str(r["profile"]) for r in prows})
                s["artifact_shas_observed"] = sorted({str(r["artifact_sha256"]) for r in prows})
                if cname == "Prospective_75":
                    p70 = next((r for r in prows if r["case_id"] == "P75_70_m0_regtri_vol"), {})
                    p46 = next((r for r in prows if r["case_id"] == "P75_46_mg_cuboid"), {})
                    s["p75_70_plans"] = p70.get("plans_verified")
                    s["p75_46_exp"] = p46.get("total_expanded_states")
                out[cname][aid] = s
            finally:
                _restore_clean_env()
    return out


def _run_product_text_route_benchmark(*, artifacts: dict[str, Any], rounds: int = 3) -> dict[str, Any]:
    """Run actual product-path text-origin frozen TypedFactNext V2 payloads through `adapter4_route.run_typed_fact_next_v2_route`."""
    QS._WT2_POST_FIX_TOOL = REPO_ROOT / "backend/scripts/eval_tools/runs/dynamic-construction-quality-closure/tools/run_post_fix_evaluation.py"
    vi = QS._load_vietnamese_138(BACKEND_DIR)
    candidates = [c for c in vi if not (bool(c.get("expect_refused")) or (c.get("expect") or {}).get("expect_refused"))]

    frozen_cases: list[dict[str, Any]] = []
    parse_ms_tot = 0.0
    for c in candidates:
        t0 = time.perf_counter()
        pr = parse_geometry_problem_locally(c["text"])
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None:
            raw = pr.payload.model_dump() if hasattr(pr.payload, "model_dump") else pr.payload
            parse_ms_tot += dt_ms
            frozen_cases.append({"case_id": c["id"], "text": c["text"], "payload": raw, "parse_ms": round(dt_ms, 3)})
        if len(frozen_cases) >= 20:
            break

    modes = [
        {"mode_id": "hybrid_only_dc_off", "dc_mode": "off", "advisor": "off", "profile": "v5_shipped"},
        {"mode_id": "m0_off", "dc_mode": "experimental", "advisor": "off", "profile": "v5_shipped"},
        {"mode_id": "v5_shipped", "dc_mode": "experimental", "advisor": "trained_policy", "profile": "v5_shipped"},
        {"mode_id": "ms_v1_scoped", "dc_mode": "experimental", "advisor": "trained_policy", "profile": "ms_v1_scoped"},
        {"mode_id": "domain_aware_93d_scoped_cap8", "dc_mode": "experimental", "advisor": "trained_policy", "profile": "domain_aware_93d_scoped_cap8"},
    ]

    # Warmup first 3 cases across all modes
    for m in modes:
        _restore_clean_env()
        os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = m["dc_mode"]
        os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
        os.environ["AXO_MODEL2_ADVISOR_MODE"] = m["advisor"]
        os.environ["AXO_MODEL2_POLICY_PROFILE"] = m["profile"]
        if m["profile"] == "domain_aware_93d_scoped_cap8":
            os.environ["AXO_MODEL2_POLICY_PATH"] = str(artifacts["DomainAware_93d"]["path"])
            os.environ["AXO_MODEL2_POLICY_SHA256"] = str(artifacts["DomainAware_93d"]["sha256"])
        for fc in frozen_cases[:3]:
            kq = adapter4_route.run_typed_fact_next_v2_route(fc["payload"])
            adapter4_route.build_adapter4_response(kq, fc["text"])
    _restore_clean_env()

    rng = random.Random(20261203)
    per_mode_case_walls: dict[str, dict[str, list[float]]] = {m["mode_id"]: {fc["case_id"]: [] for fc in frozen_cases} for m in modes}
    structural_by_mode: dict[str, dict[str, dict[str, Any]]] = {m["mode_id"]: {} for m in modes}

    for r_idx in range(rounds):
        order = list(modes)
        rng.shuffle(order)
        for m in order:
            mid = m["mode_id"]
            _restore_clean_env()
            os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = m["dc_mode"]
            os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
            os.environ["AXO_MODEL2_ADVISOR_MODE"] = m["advisor"]
            os.environ["AXO_MODEL2_POLICY_PROFILE"] = m["profile"]
            if m["profile"] == "domain_aware_93d_scoped_cap8":
                os.environ["AXO_MODEL2_POLICY_PATH"] = str(artifacts["DomainAware_93d"]["path"])
                os.environ["AXO_MODEL2_POLICY_SHA256"] = str(artifacts["DomainAware_93d"]["sha256"])
            try:
                for fc in frozen_cases:
                    cid = fc["case_id"]
                    t0 = time.perf_counter()
                    kq = adapter4_route.run_typed_fact_next_v2_route(fc["payload"])
                    resp = adapter4_route.build_adapter4_response(kq, fc["text"])
                    wall_ms = (time.perf_counter() - t0) * 1000.0
                    per_mode_case_walls[mid][cid].append(wall_ms)
                    if r_idx == 0:
                        env_ = resp["envelope"]
                        dc = env_.get("dynamic_construction") or {}
                        alt = env_.get("alternative_plans") or []
                        m2 = dc.get("model2_policy") or {}
                        structural_by_mode[mid][cid] = {
                            "route_d_status": resp["route_d"]["status"],
                            "dc_present": "dynamic_construction" in env_,
                            "dc_status": dc.get("status"),
                            "answer_agreement": dc.get("answer_agreement"),
                            "plans_count": len(alt) if alt else dc.get("plans_count", 0),
                            "payload_bytes": len(json.dumps(resp, ensure_ascii=False).encode("utf-8")),
                            "m2_profile": m2.get("profile"),
                            "m2_loaded": m2.get("loaded"),
                            "m2_policy_calls": int(m2.get("policy_calls") or 0),
                            "m2_fallback_classification": m2.get("fallback_classification"),
                            "m2_artifact_sha256": m2.get("artifact_sha256"),
                        }
            finally:
                _restore_clean_env()

    hyb_med_sum = sum(statistics.median(per_mode_case_walls["hybrid_only_dc_off"][fc["case_id"]]) for fc in frozen_cases)
    mode_summaries: dict[str, Any] = {}
    for m in modes:
        mid = m["mode_id"]
        case_meds = [statistics.median(per_mode_case_walls[mid][fc["case_id"]]) for fc in frozen_cases]
        st_rows = list(structural_by_mode[mid].values())
        med_sum = sum(case_meds)
        mode_summaries[mid] = {
            "cases": len(frozen_cases),
            "route_d_served": sum(1 for r in st_rows if r["route_d_status"] == "SERVED"),
            "dc_attached": sum(1 for r in st_rows if r["dc_present"] and r["dc_status"] is None),
            "answer_equivalent_count": sum(1 for r in st_rows if r["answer_agreement"] == "EQUIVALENT"),
            "total_plans": sum(int(r["plans_count"] or 0) for r in st_rows),
            "route_wall_median_sum_ms": round(med_sum, 2),
            "dynamic_construction_overhead_over_hybrid_ms": round(med_sum - hyb_med_sum, 2) if mid != "hybrid_only_dc_off" else 0.0,
            "route_wall_p50_ms": round(_percentile(case_meds, 50.0), 3),
            "route_wall_p95_ms": round(_percentile(case_meds, 95.0), 3),
            "mean_response_bytes": round(sum(r["payload_bytes"] for r in st_rows) / max(1, len(st_rows)), 1),
            "total_policy_calls": sum(r["m2_policy_calls"] for r in st_rows),
            "profiles_observed": sorted({str(r["m2_profile"]) for r in st_rows if r["m2_profile"] is not None}),
            "fallback_classes_observed": sorted({str(r["m2_fallback_classification"]) for r in st_rows if r["m2_fallback_classification"] is not None}),
        }

    return {
        "schema": "product-path-text-origin-route/1",
        "rounds_interleaved": rounds,
        "text_origin_cases_count": len(frozen_cases),
        "case_ids": [fc["case_id"] for fc in frozen_cases],
        "model1_local_parse_separated_ms_sum": round(parse_ms_tot, 2),
        "modes": mode_summaries,
    }


def _evaluate_gates(
    summary: dict[str, Any],
    bundle_res: dict[str, Any],
    gates: dict[str, Any],
    host_mon: dict[str, Any],
    probes: dict[str, Any],
    product_parity: dict[str, Any],
    text_route: dict[str, Any],
) -> dict[str, Any]:
    rep_ratio_limit = 1.0 + float(gates["m4_runtime_non_inferiority"]["representative_first_plan_p95_max_degradation_pct"]) / 100.0
    crit_ratio_limit = 1.0 + float(gates["m4_runtime_non_inferiority"]["critical_cohort_p95_max_degradation_pct"]) / 100.0
    rep_bundle_limit = 1.0 + float(gates["m4_runtime_non_inferiority"]["representative_complete_bundle_p95_max_degradation_pct"]) / 100.0
    target_pct = float(gates["m3_search_intelligence"]["ad_fresh_hard_first_plan_exp_reduction_target_pct"])
    idle_ok = bool(host_mon["idle_host_qualified"])

    arm_evals: dict[str, Any] = {}
    for aid in ("Arm_B_V5_OptionC_OptionB", "Arm_C_MS_V1_scoped_OptionB", "Arm_D_93d_scoped_OptionB_cap8"):
        rep1 = summary["ad_fresh_representative"]["mp_1"]["arms"][aid]
        rep3 = summary["ad_fresh_representative"]["mp_3"]["arms"][aid]
        hrd1 = summary["ad_fresh_hard"]["mp_1"]["arms"][aid]
        hrd3 = summary["ad_fresh_hard"]["mp_3"]["arms"][aid]
        p75_3 = summary["Prospective_75"]["mp_3"]["arms"][aid]
        mg_3 = summary["Multi_goal_cohort"]["mp_3"]["arms"][aid]
        ms_3 = summary["ms_final_eval"]["mp_3"]["arms"][aid]
        p75_70_plans = next(
            (r["plans_verified"] for r in summary["Prospective_75"]["mp_3"]["arm_rows_subset"][aid] if r["case_id"] == "P75_70_m0_regtri_vol"),
            0,
        )

        wrong_served_tot = sum(
            int(summary[c][m]["arms"][aid]["wrong_served"])
            for c in summary
            for m in ("mp_1", "mp_3")
        )
        false_ref_tot = sum(
            int(summary[c][m]["arms"][aid]["false_refusals"])
            for c in summary
            for m in ("mp_1", "mp_3")
        )
        v5_false_ref_tot = sum(
            int(summary[c][m]["arms"]["Arm_A_V5_shipped"]["false_refusals"])
            for c in summary
            for m in ("mp_1", "mp_3")
        )
        m0_false_ref_tot = sum(
            int(summary[c][m]["arms"]["M0_base"]["false_refusals"])
            for c in summary
            for m in ("mp_1", "mp_3")
        )
        plan_losses_v5 = {
            f"{c}_{m}": summary[c][m]["per_case_plan_diffs_vs_v5"][aid]["plan_losses_count"]
            for c in summary
            for m in ("mp_1", "mp_3")
            if summary[c][m]["per_case_plan_diffs_vs_v5"][aid]["plan_losses_count"] > 0
        }
        plan_losses_m0 = {
            f"{c}_{m}": summary[c][m]["per_case_plan_diffs_vs_m0"][aid]["plan_losses_count"]
            for c in summary
            for m in ("mp_1", "mp_3")
            if summary[c][m]["per_case_plan_diffs_vs_m0"][aid]["plan_losses_count"] > 0
        }
        new_false_ref_vs_v5 = [
            f"{c}_{m}:{d['case_id']}"
            for c in summary
            for m in ("mp_1", "mp_3")
            for d in summary[c][m]["per_case_plan_diffs_vs_v5"][aid]["plan_losses"]
            if int(d["arm_plans"]) == 0 and int(d["ref_plans"]) > 0
        ]
        new_false_ref_vs_m0 = [
            f"{c}_{m}:{d['case_id']}"
            for c in summary
            for m in ("mp_1", "mp_3")
            for d in summary[c][m]["per_case_plan_diffs_vs_m0"][aid]["plan_losses"]
            if int(d["arm_plans"]) == 0 and int(d["ref_plans"]) > 0
        ]

        m1_pass = (
            wrong_served_tot == 0
            and len(new_false_ref_vs_v5) == 0
            and len(new_false_ref_vs_m0) == 0
            and false_ref_tot <= v5_false_ref_tot
            and false_ref_tot <= m0_false_ref_tot
        )
        m2_pass = (
            p75_3["total_plans_verified"] >= int(gates["m2_multiplan_preservation"]["prospective_75_min_plans"])
            and p75_70_plans == int(gates["m2_multiplan_preservation"]["p75_70_required_plans"])
            and len(plan_losses_v5) == 0
            and len(plan_losses_m0) == 0
        )

        hrd1_vs_v5 = summary["ad_fresh_hard"]["mp_1"]["comparisons_vs_v5"][aid]
        rep3_vs_v5 = summary["ad_fresh_representative"]["mp_3"]["comparisons_vs_v5"][aid]
        rep1_vs_v5 = summary["ad_fresh_representative"]["mp_1"]["comparisons_vs_v5"][aid]
        hrd_fp_red_pct = -hrd1_vs_v5["first_plan_expansions"]["pct_change"]
        rep_mp3_red_pct = -rep3_vs_v5["total_expansions"]["pct_change"]
        m3_target_met = (hrd_fp_red_pct >= target_pct) and (hrd1_vs_v5["first_plan_expansions"]["sign_test_p"] < 0.05)

        bnd_rep = bundle_res["ad_fresh_representative"]["comparisons_vs_v5"][aid]
        bnd_p75 = bundle_res["Prospective_75"]["comparisons_vs_v5"][aid]
        rep_point_ok = (
            rep1_vs_v5["first_plan_latency_ratio"]["p95_ratio"] <= rep_ratio_limit
            and rep3_vs_v5["full_search_latency_ratio"]["p95_ratio"] <= rep_ratio_limit
            and bnd_rep["e2e_p95_ratio"] <= rep_bundle_limit
        )
        rep_ci_ok = (
            rep1_vs_v5["first_plan_latency_ratio"]["p95_paired_ci_95"][1] <= rep_ratio_limit
            and rep3_vs_v5["full_search_latency_ratio"]["p95_paired_ci_95"][1] <= rep_ratio_limit
            and bnd_rep["e2e_p95_paired_ci_95"][1] <= rep_bundle_limit
        )

        crit_point_ok = True
        crit_ci_ok = True
        crit_ratios: dict[str, Any] = {}
        for cname in ("ad_fresh_hard", "ad_fresh_structural_holdout", "Prospective_75", "ms_final_eval", "Multi_goal_cohort"):
            c1 = summary[cname]["mp_1"]["comparisons_vs_v5"][aid]
            c3 = summary[cname]["mp_3"]["comparisons_vs_v5"][aid]
            fp_r = c1["first_plan_latency_ratio"]["p95_ratio"]
            fp_ci = c1["first_plan_latency_ratio"]["p95_paired_ci_95"]
            full_r = c3["full_search_latency_ratio"]["p95_ratio"]
            full_ci = c3["full_search_latency_ratio"]["p95_paired_ci_95"]
            if fp_r > crit_ratio_limit or full_r > crit_ratio_limit:
                crit_point_ok = False
            if fp_ci[1] > crit_ratio_limit or full_ci[1] > crit_ratio_limit:
                crit_ci_ok = False
            crit_ratios[cname] = {
                "mp1_fp_p95_ratio": fp_r,
                "mp1_fp_p95_ci95": fp_ci,
                "mp3_full_p95_ratio": full_r,
                "mp3_full_p95_ci95": full_ci,
            }
        if bnd_p75["e2e_p95_ratio"] > crit_ratio_limit:
            crit_point_ok = False
        if bnd_p75["e2e_p95_paired_ci_95"][1] > crit_ratio_limit:
            crit_ci_ok = False

        arm_evals[aid] = {
            "m1_pass": m1_pass,
            "wrong_served_total": wrong_served_tot,
            "historical_unsolved_positives_total": false_ref_tot,
            "new_false_refusals_vs_v5": new_false_ref_vs_v5,
            "new_false_refusals_vs_m0": new_false_ref_vs_m0,
            "m2_pass": m2_pass,
            "prospective_75_mp3_plans": p75_3["total_plans_verified"],
            "p75_70_plans": p75_70_plans,
            "multigoal_mp3_plans": mg_3["total_plans_verified"],
            "ms_final_eval_mp3_plans": ms_3["total_plans_verified"],
            "plan_losses_vs_v5": plan_losses_v5,
            "plan_losses_vs_m0": plan_losses_m0,
            "m3_fresh_hard_first_plan_exp_reduction_pct": round(hrd_fp_red_pct, 2),
            "m3_fresh_hard_fp_sign_p_scientific": hrd1_vs_v5["first_plan_expansions"].get("sign_test_p_scientific"),
            "m3_fresh_rep_mp3_exp_reduction_pct": round(rep_mp3_red_pct, 2),
            "m3_fresh_rep_mp1_exp_reduction_pct": round(-rep1_vs_v5["first_plan_expansions"]["pct_change"], 2),
            "m3_target_10pct_met": m3_target_met,
            "m4_rep_mp1_fp_p95_ratio": rep1_vs_v5["first_plan_latency_ratio"]["p95_ratio"],
            "m4_rep_mp1_fp_p95_ci95": rep1_vs_v5["first_plan_latency_ratio"]["p95_paired_ci_95"],
            "m4_rep_mp3_full_p95_ratio": rep3_vs_v5["full_search_latency_ratio"]["p95_ratio"],
            "m4_rep_mp3_full_p95_ci95": rep3_vs_v5["full_search_latency_ratio"]["p95_paired_ci_95"],
            "m4_rep_bundle_e2e_p95_ratio": bnd_rep["e2e_p95_ratio"],
            "m4_rep_bundle_e2e_p95_ci95": bnd_rep["e2e_p95_paired_ci_95"],
            "m4_p75_bundle_e2e_p95_ratio": bnd_p75["e2e_p95_ratio"],
            "m4_p75_bundle_e2e_p95_ci95": bnd_p75["e2e_p95_paired_ci_95"],
            "m4_critical_cohort_ratios": crit_ratios,
            "m4_point_pass": rep_point_ok and crit_point_ok,
            "m4_ci_within_margin": rep_ci_ok and crit_ci_ok,
            "m4_full_non_inferiority_verified": idle_ok and rep_point_ok and crit_point_ok and rep_ci_ok and crit_ci_ok,
        }

    # Check M5 zero unbounded RSS growth + M4/M5 wiring checks
    m5_pass = all(
        float(probes[a]["rss_growth_during_100_cases_mb"]) <= 32.0 and probes[a]["load_failure_reason"] is None
        for a in ("Arm_A_V5_shipped", "Arm_C_MS_V1_scoped_OptionB", "Arm_D_93d_scoped_OptionB_cap8")
    )
    prod_ok = (
        product_parity["Prospective_75"]["M0_base"]["total_plans_verified"] == 142
        and product_parity["Prospective_75"]["Arm_A_V5_shipped"]["total_plans_verified"] == 142
        and product_parity["Prospective_75"]["Arm_C_MS_V1_scoped_OptionB"]["total_plans_verified"] == 142
        and product_parity["Prospective_75"]["Arm_D_93d_scoped_OptionB_cap8"]["total_plans_verified"] == 142
    )
    text_ok = (
        text_route["modes"]["v5_shipped"]["route_d_served"] == text_route["text_origin_cases_count"]
        and text_route["modes"]["ms_v1_scoped"]["route_d_served"] == text_route["text_origin_cases_count"]
        and text_route["modes"]["ms_v1_scoped"]["answer_equivalent_count"] == text_route["modes"]["ms_v1_scoped"]["dc_attached"]
    )
    return {
        "idle_host_qualified": idle_ok,
        "representative_limit": rep_ratio_limit,
        "critical_limit": crit_ratio_limit,
        "m5_resource_efficiency_pass": m5_pass,
        "product_engine_parity_142_all_arms": prod_ok,
        "product_text_route_wiring_ok": text_ok,
        "arms": arm_evals,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe-arm", type=str, default=None)
    ap.add_argument("--recompute-gates-only", action="store_true", help="Recompute gate_evaluation strictly from saved CONTROLLED_RUNTIME_QUALIFICATION.json without altering measurements.")
    ap.add_argument("--rounds", type=int, default=5)
    args = ap.parse_args()
    if args.probe_arm is not None:
        return _run_subprocess_probe(args.probe_arm)
    if args.recompute_gates_only:
        gates = json.loads((MANIFESTS_DIR / "preregistered_adoption_gates.json").read_text(encoding="utf-8"))
        qdoc = json.loads(QUAL_OUT_PATH.read_text(encoding="utf-8"))
        qdoc["gate_evaluation"] = _evaluate_gates(
            qdoc["cohorts"],
            qdoc["complete_bundle_compile_mp3"],
            gates,
            qdoc["host_monitoring"],
            qdoc["isolated_subprocess_probes"],
            qdoc["product_engine_parity_mp3"],
            qdoc["product_text_route_wiring"],
        )
        QUAL_OUT_PATH.write_text(json.dumps(qdoc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({aid: {"m1_pass": v["m1_pass"], "m2_pass": v["m2_pass"], "m3_target_10pct_met": v["m3_target_10pct_met"], "m4_point_pass": v["m4_point_pass"], "m4_ci_within_margin": v["m4_ci_within_margin"], "m4_full_non_inferiority_verified": v["m4_full_non_inferiority_verified"]} for aid, v in qdoc["gate_evaluation"]["arms"].items()}, indent=2), flush=True)
        return 0

    t0 = time.perf_counter()
    TMP_QUAL_DIR.mkdir(parents=True, exist_ok=True)
    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)

    eff_manifest = json.loads((MANIFESTS_DIR / "effective_candidate_manifest.json").read_text(encoding="utf-8"))
    gates = json.loads((MANIFESTS_DIR / "preregistered_adoption_gates.json").read_text(encoding="utf-8"))
    baseline_rec = json.loads((RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").read_text(encoding="utf-8"))

    # Write append-only prose margin correction receipt if not already written
    prose_correction = {
        "schema_version": "prose-margin-correction-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_gates_file": str(MANIFESTS_DIR / "preregistered_adoption_gates.json"),
        "locked_gates_sha256": _sha256_file(MANIFESTS_DIR / "preregistered_adoption_gates.json"),
        "correction": (
            "Preregistered adoption gates strictly lock `representative_first_plan_p95_max_degradation_pct = 5.0` "
            "(ratio <= 1.05) and `representative_complete_bundle_p95_max_degradation_pct = 5.0` (ratio <= 1.05) for "
            "`ad_fresh_representative`, while locking `critical_cohort_p95_max_degradation_pct = 10.0` (ratio <= 1.10) "
            "for critical cohorts (`ad_fresh_hard`, `ad_fresh_structural_holdout`, `Prospective_75`, `Multi_goal_cohort`, "
            "`ms_final_eval`). Any prior handoff prose paraphrasing the representative margin as <= 1.10 is superseded by the locked 1.05 gate."
        ),
    }
    PROSE_CORRECTION_PATH.write_text(json.dumps(prose_correction, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    cohorts = _load_normalized_cohorts()
    arms, pol_by_arm = _build_arms(eff_manifest, baseline_rec["preserved_policy_artifacts"])
    planner = DynamicConstructionPlanner(mode="v2")

    host_samples: list[dict[str, Any]] = [_sample_host_state_detailed("pre_warmup")]

    # 1) Warmup pass (12 representative cases across all arms and mp)
    for mp in (1, 3):
        for arm in arms:
            aid = arm["arm_id"]
            for it in cohorts["ad_fresh_representative"][:12]:
                AM._eval_one_case(planner, it, pol_by_arm[aid], arm, mp, record_structural=False)
    host_samples.append(_sample_host_state_detailed("post_warmup"))
    print("Completed warmup pass.", flush=True)

    # 2) 5 interleaved balanced rounds across all 6 cohorts at mp=1 and mp=3 (optimized-s2)
    cohort_order = ("ad_fresh_representative", "ad_fresh_hard", "ad_fresh_structural_holdout", "Prospective_75", "ms_final_eval", "Multi_goal_cohort")
    n_rounds = int(args.rounds)
    rng = random.Random(20261203)
    raw_per_case: dict[str, Any] = {c: {"mp_1": {}, "mp_3": {}} for c in cohort_order}

    for cname in cohort_order:
        items = cohorts[cname]
        for mp in (1, 3):
            mp_k = f"mp_{mp}"
            per_arm_case_rows: dict[str, list[dict[str, Any]]] = {a["arm_id"]: [{} for _ in items] for a in arms}
            per_arm_times: dict[str, list[dict[str, list[float]]]] = {
                a["arm_id"]: [{"wall": [], "fp": [], "full": []} for _ in items]
                for a in arms
            }
            for r_idx in range(n_rounds):
                arm_order = list(arms)
                rng.shuffle(arm_order)
                for arm in arm_order:
                    aid = arm["arm_id"]
                    pol = pol_by_arm[aid]
                    for idx, it in enumerate(items):
                        res = AM._eval_one_case(planner, it, pol, arm, mp, record_structural=(r_idx == 0))
                        per_arm_times[aid][idx]["wall"].append(res["wall_ms"])
                        per_arm_times[aid][idx]["fp"].append(res["fp_ms"])
                        per_arm_times[aid][idx]["full"].append(res["full_ms"])
                        if r_idx == 0:
                            per_arm_case_rows[aid][idx] = res
                if mp == 3 and cname in ("ad_fresh_representative", "ad_fresh_hard", "Prospective_75"):
                    host_samples.append(_sample_host_state_detailed(f"post_{cname}_{mp_k}_r{r_idx + 1}"))
            for arm in arms:
                aid = arm["arm_id"]
                merged_rows = []
                for idx in range(len(items)):
                    row = dict(per_arm_case_rows[aid][idx])
                    ts = per_arm_times[aid][idx]
                    row["median_wall_ms"] = round(statistics.median(ts["wall"]), 4)
                    row["median_fp_ms"] = round(statistics.median(ts["fp"]), 4)
                    row["median_full_ms"] = round(statistics.median(ts["full"]), 4)
                    row["all_wall_ms"] = [round(x, 4) for x in ts["wall"]]
                    row["all_fp_ms"] = [round(x, 4) for x in ts["fp"]]
                    row["all_full_ms"] = [round(x, 4) for x in ts["full"]]
                    merged_rows.append(row)
                raw_per_case[cname][mp_k][aid] = merged_rows
        print(f"Completed {n_rounds} interleaved rounds on {cname} ({len(items)} cases).", flush=True)

    # 3) Summarize & run exact sign tests + paired/cluster bootstrap CIs
    summary: dict[str, Any] = {}
    compact_receipt: dict[str, Any] = {}
    seed_counter = 100
    for cname in cohort_order:
        summary[cname] = {}
        compact_receipt[cname] = {}
        for mp in (1, 3):
            mp_k = f"mp_{mp}"
            rows_by_arm = raw_per_case[cname][mp_k]
            arm_sums = {aid: AM._summarize_arm_cohort(rows_by_arm[aid]) for aid in rows_by_arm}
            v5_rows = rows_by_arm["Arm_A_V5_shipped"]
            m0_rows = rows_by_arm["M0_base"]
            ctrl_rows = rows_by_arm["Arm_B_V5_OptionC_OptionB"]
            cmp_v5, cmp_m0, cmp_ctrl, diff_v5, diff_m0 = {}, {}, {}, {}, {}
            for aid in rows_by_arm:
                seed_counter += 40
                cmp_v5[aid] = _compare_pair_with_exact_p(rows_by_arm[aid], v5_rows, seed_base=seed_counter)
                cmp_m0[aid] = _compare_pair_with_exact_p(rows_by_arm[aid], m0_rows, seed_base=seed_counter + 12)
                cmp_ctrl[aid] = _compare_pair_with_exact_p(rows_by_arm[aid], ctrl_rows, seed_base=seed_counter + 24)
                diff_v5[aid] = AM._plan_diffs_against_ref(rows_by_arm[aid], v5_rows, cname)
                diff_m0[aid] = AM._plan_diffs_against_ref(rows_by_arm[aid], m0_rows, cname)
            summary[cname][mp_k] = {
                "arms": arm_sums,
                "comparisons_vs_v5": cmp_v5,
                "comparisons_vs_m0": cmp_m0,
                "comparisons_vs_v5_optC": cmp_ctrl,
                "per_case_plan_diffs_vs_v5": diff_v5,
                "per_case_plan_diffs_vs_m0": diff_m0,
                "arm_rows_subset": {
                    aid: [r for r in rows_by_arm[aid] if r["case_id"] in ("P75_70_m0_regtri_vol", "P75_46_mg_cuboid")]
                    for aid in rows_by_arm
                },
            }
            compact_receipt[cname][mp_k] = {
                aid: [
                    {
                        "case_id": r["case_id"],
                        "solved": r["solved"],
                        "plans_verified": r["plans_verified"],
                        "fp_exp": r["first_plan_expanded_states"],
                        "tot_exp": r["total_expanded_states"],
                        "median_fp_ms": r["median_fp_ms"],
                        "median_full_ms": r["median_full_ms"],
                        "answers": r["answers"],
                    }
                    for r in rows_by_arm[aid]
                ]
                for aid in rows_by_arm
            }

    # 4) Complete bundle interleaved 3 rounds on ad_fresh_representative & Prospective_75
    bundle_res = {
        "ad_fresh_representative": AM._evaluate_complete_bundles_interleaved(
            planner, cohorts["ad_fresh_representative"], arms, pol_by_arm, cohort_label="ad_fresh_representative", rounds=3
        ),
        "Prospective_75": AM._evaluate_complete_bundles_interleaved(
            planner, cohorts["Prospective_75"], arms, pol_by_arm, cohort_label="Prospective_75", rounds=3
        ),
    }
    host_samples.append(_sample_host_state_detailed("post_bundles"))
    print("Completed complete-bundle interleaved benchmark.", flush=True)

    # 5) Actual product engine SEARCH_ENGINES['optimized'] parity via env-wired `plan_for_advisor_mode`
    product_parity = _run_product_engine_wiring_parity(planner, cohorts, arms)
    host_samples.append(_sample_host_state_detailed("post_product_engine"))
    print("Completed product engine parity via plan_for_advisor_mode.", flush=True)

    # 6) Actual product-path text-origin frozen TypedFactNext V2 route benchmark (3 interleaved rounds)
    text_route = _run_product_text_route_benchmark(artifacts=baseline_rec["preserved_policy_artifacts"], rounds=3)
    host_samples.append(_sample_host_state_detailed("post_product_text"))
    print("Completed product-path text-origin TypedFactNext benchmark.", flush=True)

    # 7) Isolated child subprocess probes via actual `plan_for_advisor_mode`
    probes: dict[str, Any] = {}
    clean_env = {**BASE_CLEAN_ENV, "ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    for arm in arms:
        aid = arm["arm_id"]
        pr = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--probe-arm", aid],
            cwd=str(REPO_ROOT),
            env=clean_env,
            capture_output=True,
            text=True,
            check=True,
            timeout=240,
        )
        probes[aid] = json.loads(pr.stdout.strip().splitlines()[-1])
    host_samples.append(_sample_host_state_detailed("post_probes"))
    print("Completed isolated subprocess probes.", flush=True)

    bg_vals = [float(s["background_cpu_pct"]) for s in host_samples]
    tot_vals = [float(s["total_cpu_load_pct"]) for s in host_samples]
    ram_vals = [float(s["free_ram_gb"]) for s in host_samples]
    ss1_ll = any(bool(s["llama_server_pids"]) for s in host_samples)
    max_bg_cpu = max(bg_vals) if bg_vals else 100.0
    max_tot_cpu = max(tot_vals) if tot_vals else 100.0

    host_mon = {
        "measurement_method": "two_snapshot_powershell_get_process_delta_1500ms_excluding_bench_pid_and_children_plus_win32_loadpercentage",
        "samples": host_samples,
        "max_background_cpu_pct": round(max_bg_cpu, 2),
        "mean_background_cpu_pct": round(sum(bg_vals) / max(1, len(bg_vals)), 2),
        "max_total_cpu_load_pct": round(max_tot_cpu, 2),
        "mean_total_cpu_load_pct": round(sum(tot_vals) / max(1, len(tot_vals)), 2),
        "min_free_ram_gb": round(min(ram_vals), 3),
        "ss1_llama_server_detected": ss1_ll,
        "idle_host_threshold_pct": 15.0,
        "idle_host_qualified": (max_bg_cpu <= 15.0) and (not ss1_ll),
    }

    gate_eval = _evaluate_gates(summary, bundle_res, gates, host_mon, probes, product_parity, text_route)

    RAW_OUT_PATH.write_text(json.dumps(raw_per_case, ensure_ascii=False), encoding="utf-8")
    raw_sha = _sha256_file(RAW_OUT_PATH)
    PER_CASE_SUMMARY_PATH.write_text(json.dumps(compact_receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    qual_doc = {
        "schema_version": "model2-controlled-runtime-qualification/2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_elapsed_s": round(time.perf_counter() - t0, 2),
        "effective_candidate_manifest_sha256": _sha256_file(MANIFESTS_DIR / "effective_candidate_manifest.json"),
        "preregistered_gates_sha256": _sha256_file(MANIFESTS_DIR / "preregistered_adoption_gates.json"),
        "prose_margin_correction_receipt_sha256": _sha256_file(PROSE_CORRECTION_PATH),
        "raw_per_case_file": str(RAW_OUT_PATH),
        "raw_per_case_sha256": raw_sha,
        "rounds_interleaved": n_rounds,
        "host_monitoring": host_mon,
        "cohorts": summary,
        "complete_bundle_compile_mp3": bundle_res,
        "product_engine_parity_mp3": product_parity,
        "product_text_route_wiring": text_route,
        "isolated_subprocess_probes": probes,
        "gate_evaluation": gate_eval,
        "epistemic_boundaries": {
            "optimality_claim": "BEST_FOUND_UNDER_DEFINED_BUDGET",
            "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
            "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
            "PRODUCTION_DEPLOYMENT_VERIFIED": "NO",
            "linux_profile_status": baseline_rec["linux_profile_status"],
        },
    }
    QUAL_OUT_PATH.write_text(json.dumps(qual_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "elapsed_s": qual_doc["total_elapsed_s"],
        "max_bg_cpu_pct": host_mon["max_background_cpu_pct"],
        "mean_bg_cpu_pct": host_mon["mean_background_cpu_pct"],
        "max_total_cpu_pct": host_mon["max_total_cpu_load_pct"],
        "idle_host_qualified": host_mon["idle_host_qualified"],
        "arm_c_eval": {
            k: gate_eval["arms"]["Arm_C_MS_V1_scoped_OptionB"][k]
            for k in (
                "m1_pass", "m2_pass", "m3_fresh_hard_first_plan_exp_reduction_pct",
                "m3_fresh_rep_mp3_exp_reduction_pct", "m4_rep_mp1_fp_p95_ci95",
                "m4_rep_mp3_full_p95_ci95", "m4_rep_bundle_e2e_p95_ci95",
                "m4_point_pass", "m4_ci_within_margin", "m4_full_non_inferiority_verified",
            )
        },
        "arm_d_eval": {
            k: gate_eval["arms"]["Arm_D_93d_scoped_OptionB_cap8"][k]
            for k in (
                "m1_pass", "m2_pass", "m3_fresh_hard_first_plan_exp_reduction_pct",
                "m3_fresh_rep_mp3_exp_reduction_pct", "m4_rep_mp1_fp_p95_ci95",
                "m4_rep_mp3_full_p95_ci95", "m4_rep_bundle_e2e_p95_ci95",
                "m4_point_pass", "m4_ci_within_margin", "m4_full_non_inferiority_verified",
            )
        },
        "product_engine_parity_142_all_arms": gate_eval["product_engine_parity_142_all_arms"],
        "product_text_route_wiring_ok": gate_eval["product_text_route_wiring_ok"],
        "m5_resource_efficiency_pass": gate_eval["m5_resource_efficiency_pass"],
    }, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
