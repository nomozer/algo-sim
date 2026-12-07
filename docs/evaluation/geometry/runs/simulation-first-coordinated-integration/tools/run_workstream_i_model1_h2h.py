# -*- coding: utf-8 -*-
"""Workstream I — Model 1 Offline Head-to-Head & Bounded Fallback Ablation on Integrated Subject."""
from __future__ import annotations

from collections import Counter
import copy
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
if not os.environ.get("LOCAL_SLM_CACHE_DIR"):
    os.environ["LOCAL_SLM_CACHE_DIR"] = "/tmp/axo-slm"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["AXO_CONSTRUCTION_EXECUTION_MODE"] = "inline"
os.environ["AXO_SIMULATION_FIRST_MODE"] = "on"

SCRIPT_PATH = Path(__file__).resolve()
RUN_DIR = SCRIPT_PATH.parents[1]
WT_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = WT_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
P12_DIR = WT_ROOT / "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration"
P13_DIR = WT_ROOT / "docs/evaluation/geometry/runs/model1-semantic-robustness-simulation-correction"
OUT_JSON = RUN_DIR / "workstream_i_model1_h2h.json"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(P13_DIR / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.response_projection import project_api_response_for_role  # noqa: E402
from run_model1_phase2_comparative_eval import _check_positive_oracle_phase2  # noqa: E402
import step2_capability_inventory_and_paired_diagnosis as P13_S2  # noqa: E402


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def _pctl(vals: list[float], q: float) -> float:
    if not vals:
        return 0.0
    xs = sorted(vals)
    idx = (len(xs) - 1) * q
    lo = math.floor(idx)
    hi = min(len(xs) - 1, math.ceil(idx))
    frac = idx - lo
    return round(xs[lo] * (1.0 - frac) + xs[hi] * frac, 2)


def _list_llama_pids() -> list[int]:
    out = subprocess.check_output(
        ["tasklist", "/FI", "IMAGENAME eq llama-server.exe", "/FO", "CSV", "/NH"],
        text=True,
        errors="replace",
    )
    pids: list[int] = []
    for line in out.splitlines():
        line = line.strip()
        if not line or "llama-server.exe" not in line.lower():
            continue
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) >= 2 and parts[1].isdigit():
            pids.append(int(parts[1]))
    return sorted(pids)


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_psapi = ctypes.WinDLL("psapi", use_last_error=True)


def _proc_peak_ws_mib(pid: int | None) -> float:
    if os.name != "nt" or not pid:
        return 0.0
    h = _kernel32.OpenProcess(0x1010, False, int(pid))
    if not h:
        return 0.0
    try:
        pmc = PROCESS_MEMORY_COUNTERS_EX()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS_EX)
        if not _psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            return 0.0
        return round(pmc.PeakWorkingSetSize / (1024**2), 2)
    finally:
        _kernel32.CloseHandle(h)


def _check_student_projection_leaks(raw_resp: dict[str, Any]) -> list[str]:
    projected = project_api_response_for_role(copy.deepcopy(raw_resp), audience="student")
    leaks: list[str] = []
    if projected.get("audience") != "student":
        leaks.append(f"bad_audience:{projected.get('audience')}")
    rd = projected.get("route_d") or {}
    for k in ("answers", "exact_results", "numeric_results"):
        if rd.get(k):
            leaks.append(f"route_d.{k}")
    env = projected.get("envelope") or {}
    hp = env.get("hybrid_preview")
    if isinstance(hp, dict) and hp.get("answers"):
        leaks.append("envelope.hybrid_preview.answers")
    sc = env.get("scene3d") or {}
    for st in sc.get("steps") or []:
        if isinstance(st, dict) and st.get("step_kind") == "FINAL_RESULT":
            leaks.append("scene3d.steps.FINAL_RESULT")
    return leaks


def _eval_case(
    case: dict[str, Any],
    *,
    model_key: str,
    wire_format: str,
    recovery_mode: str,
    runtime_profile: str,
    rt: Any,
    pol: Any,
) -> dict[str, Any]:
    prompt = case.get("text") or case.get("prompt") or ""
    exp_status = str(case.get("expected_status") or "SERVED").upper()
    exp_oracle = case.get("expected_oracle") or case.get("expected_answer")

    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = runtime_profile
    t0 = time.perf_counter()
    out = AIR.route_text_input_local_slm(
        prompt,
        model_key=model_key,
        runtime=rt,
        allow_download=False,
        closure_mode="v9",
        normalizer_version="v4",
        use_verified_normalizer=True,
        wire_format=wire_format,
        recovery_mode=recovery_mode,
        use_cache=False,
        cache_prompt=True,
        policy=pol,
        timeout_seconds=30.0,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    resp = out.response or {}
    rd = resp.get("route_d") or {}
    env = resp.get("envelope") or {}
    cfg = env.get("config") or {}
    tel = rd.get("adaptive_telemetry") or {}
    ref = rd.get("refusal") or {}

    status = str(out.status or rd.get("status") or "REFUSED").upper()
    ext_mode = str(rd.get("extraction_mode") or "")
    slm_calls = int(rd.get("slm_inference_calls") or 0)
    slm_invoked = bool("SLM" in str(tel.get("chosen_route") or "") or "SLM" in ext_mode or slm_calls > 0)
    ref_code = None if status == "SERVED" else (ref.get("reason_code") or ref.get("code") or tel.get("fallback_reason") or "REFUSED")
    answers = rd.get("answers") or {}
    oracle_ok: bool | None = None
    if exp_status == "SERVED" and status == "SERVED" and exp_oracle:
        exact_list = exp_oracle if isinstance(exp_oracle, list) else [str(exp_oracle)]
        ok_o, _ = _check_positive_oracle_phase2(answers, exact_oracles=exact_list)
        oracle_ok = bool(ok_o)

    sc_cfg = ((rd.get("scene_configuration") or {}).get("kind")) or ((env.get("scene_configuration") or {}).get("kind"))
    dc_meta = rd.get("construction_metadata") or {}
    dc_status = dc_meta.get("dynamic_construction_status") or env.get("dynamic_construction_status")
    leaks = _check_student_projection_leaks(resp) if status == "SERVED" else []

    raw_expected_ok = bool(status == exp_status and (oracle_ok is not False))
    simfirst_adj_ok = raw_expected_ok or bool(
        exp_status == "REFUSED"
        and status == "SERVED"
        and sc_cfg == "SIMULATION_FIRST_ILLUSTRATIVE"
    )
    return {
        "case_id": case["case_id"],
        "stratum": case.get("stratum") or case.get("axis") or case.get("probe_type") or "",
        "expected_status": exp_status,
        "status": status,
        "raw_expected_ok": raw_expected_ok,
        "simfirst_adjudicated_ok": simfirst_adj_ok,
        "wrong_served_raw": bool(exp_status == "REFUSED" and status == "SERVED"),
        "wrong_served_simfirst": bool(exp_status == "REFUSED" and status == "SERVED" and sc_cfg != "SIMULATION_FIRST_ILLUSTRATIVE"),
        "extraction_mode": ext_mode,
        "chosen_route": tel.get("chosen_route"),
        "refusal_code": ref_code,
        "slm_invoked": slm_invoked,
        "slm_inference_calls": slm_calls,
        "wire_fallback_attempted": rd.get("wire_fallback_attempted"),
        "wire_fallback_trigger": rd.get("wire_fallback_trigger"),
        "wire_fallback_recovered": rd.get("wire_fallback_recovered"),
        "wire_fallback_ms": rd.get("wire_fallback_ms"),
        "total_ms": round(float(tel.get("total_ms") or elapsed_ms), 2),
        "oracle_ok": oracle_ok,
        "answers_count": len(answers),
        "scene_configuration_kind": sc_cfg,
        "dynamic_construction_status": dc_status,
        "frames_count": len(cfg.get("frames") or []),
        "view_steps_count": len(cfg.get("view_steps") or []),
        "student_projection_leaks": leaks,
    }


def _summarize(rows: list[dict[str, Any]], *, exposure_status: str) -> dict[str, Any]:
    pos = [r for r in rows if r["expected_status"] == "SERVED"]
    neg = [r for r in rows if r["expected_status"] == "REFUSED"]
    pos_slm = [r for r in pos if r["slm_invoked"]]
    neg_slm = [r for r in neg if r["slm_invoked"]]
    pos_par = [r for r in pos if not r["slm_invoked"]]
    served_lat = [r["total_ms"] for r in rows if r["status"] == "SERVED"]
    ref_lat = [r["total_ms"] for r in rows if r["status"] != "SERVED"]
    all_lat = [r["total_ms"] for r in rows]
    fb_attempts = [r for r in rows if r.get("wire_fallback_attempted")]
    fb_recovered = [r for r in fb_attempts if r.get("wire_fallback_recovered") is True]

    return {
        "exposure_status": exposure_status,
        "total": len(rows),
        "positive_total": len(pos),
        "positive_served": sum(1 for r in pos if r["status"] == "SERVED"),
        "positive_oracle_ok_count": sum(1 for r in pos if r["status"] == "SERVED" and r.get("oracle_ok") is not False),
        "negative_total": len(neg),
        "negative_safe_refused": sum(1 for r in neg if r["status"] == "REFUSED"),
        "wrong_served_raw": sum(1 for r in rows if r["wrong_served_raw"]),
        "wrong_served_simfirst": sum(1 for r in rows if r["wrong_served_simfirst"]),
        "raw_lock_expected_match": sum(1 for r in rows if r["raw_expected_ok"]),
        "simfirst_adjudicated_match": sum(1 for r in rows if r["simfirst_adjudicated_ok"]),
        "local_parser_pos_served": f"{sum(1 for r in pos_par if r['status'] == 'SERVED')}/{len(pos_par)}",
        "slm_pos_served": f"{sum(1 for r in pos_slm if r['status'] == 'SERVED')}/{len(pos_slm)}",
        "slm_neg_safe_refused": f"{sum(1 for r in neg_slm if r['status'] == 'REFUSED')}/{len(neg_slm)}",
        "slm_invoked_total": sum(1 for r in rows if r["slm_invoked"]),
        "total_slm_inference_calls": sum(int(r.get("slm_inference_calls") or 0) for r in rows),
        "wire_fallback_attempted_count": len(fb_attempts),
        "wire_fallback_recovered_count": len(fb_recovered),
        "wire_fallback_triggers": dict(Counter(str(r.get("wire_fallback_trigger")) for r in fb_attempts)),
        "student_projection_leaks_count": sum(len(r["student_projection_leaks"]) for r in rows),
        "latency_all_p50_ms": _pctl(all_lat, 0.5),
        "latency_all_p95_ms": _pctl(all_lat, 0.95),
        "latency_served_p50_ms": _pctl(served_lat, 0.5),
        "latency_served_p95_ms": _pctl(served_lat, 0.95),
        "latency_refused_p50_ms": _pctl(ref_lat, 0.5),
        "latency_refused_p95_ms": _pctl(ref_lat, 0.95),
        "error_breakdown": dict(Counter(str(r.get("refusal_code") or "SERVED") for r in rows)),
    }


def _paired_diff(rows_a: list[dict[str, Any]], rows_b: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_a = {r["case_id"]: r for r in rows_a}
    by_b = {r["case_id"]: r for r in rows_b}
    diffs: list[dict[str, Any]] = []
    for cid in sorted(set(by_a) & set(by_b)):
        ra, rb = by_a[cid], by_b[cid]
        if (ra["status"], ra["raw_expected_ok"], ra["oracle_ok"]) != (rb["status"], rb["raw_expected_ok"], rb["oracle_ok"]):
            diffs.append(
                {
                    "case_id": cid,
                    "expected_status": ra["expected_status"],
                    "arm_a": {"status": ra["status"], "refusal_code": ra["refusal_code"], "raw_ok": ra["raw_expected_ok"], "mode": ra["extraction_mode"]},
                    "arm_b": {"status": rb["status"], "refusal_code": rb["refusal_code"], "raw_ok": rb["raw_expected_ok"], "mode": rb["extraction_mode"]},
                }
            )
    return diffs


def main() -> int:
    pre_llama = set(_list_llama_pids())
    assert len(pre_llama) == 0, f"Pre-existing llama-server processes: {sorted(pre_llama)}"

    slm_root = Path(os.environ.get("LOCAL_SLM_CACHE_DIR") or "/tmp/axo-slm")
    active_model_path = slm_root / "active_model.json"
    active_sha_before = hashlib.sha256(active_model_path.read_bytes()).hexdigest()

    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    p12_24 = json.loads((P12_DIR / "inputs/phase12-live-acceptance.lock.json").read_text(encoding="utf-8"))["cases"]
    pert_18 = P13_S2._load_perturbation_probes()
    comp_12 = P13_S2._load_semantic_primitive_and_comp_probes()
    p13_54 = json.loads((P13_DIR / "inputs/phase13-independent-acceptance.lock.json").read_text(encoding="utf-8"))["cases"]

    datasets = [
        ("Phase12_Live_24", p12_24, "PRODUCT_REGRESSION"),
        ("PERT-ABC", pert_18, "DEVELOPMENT_PERTURBATION_SUITE"),
        ("Primitives_Compositional_12", comp_12, "DEVELOPMENT_DIAGNOSTIC_SUITE"),
        ("Phase13_PostPub_54", p13_54, "EXPOSED_POST_PUBLICATION_REGRESSION_ONLY"),
    ]

    arms_cfg = [
        ("Arm_H_Stabilized", P13_S2.P11_KEY, "bounded_fallback_r2_v10", "same_model_bounded", "p4", P13_S2._register_p11_env),
        ("Arm_H_NoFallback", P13_S2.P11_KEY, "capability_dual_v10_r2", "same_model_bounded", "p4", P13_S2._register_p11_env),
        ("Arm_D_Incumbent_AxoV10R_P8S", P13_S2.V10R_KEY, "compact_tuple_v10", "same_model_bounded", "p4", P13_S2._register_v10r_env),
    ]

    arms_results: dict[str, Any] = {}
    for arm_name, mkey, wire_fmt, rec_mode, prof, reg_fn in arms_cfg:
        print(f"[H2H] Running {arm_name} ({wire_fmt})...", flush=True)
        reg_fn()
        clear_local_geometry_parser_cache()
        LSR.get_shared_local_slm_extraction_cache().clear()
        rt = LSR.get_shared_local_slm_runtime()
        peak_llama_rss_mib = 0.0
        arm_ds: dict[str, Any] = {}
        try:
            for ds_name, cases, exp_status in datasets:
                rows: list[dict[str, Any]] = []
                for c in cases:
                    r = _eval_case(
                        c,
                        model_key=mkey,
                        wire_format=wire_fmt,
                        recovery_mode=rec_mode,
                        runtime_profile=prof,
                        rt=rt,
                        pol=pol,
                    )
                    rows.append(r)
                    for pid in _list_llama_pids():
                        if pid not in pre_llama:
                            peak_llama_rss_mib = max(peak_llama_rss_mib, _proc_peak_ws_mib(pid))
                arm_ds[ds_name] = {
                    "summary": _summarize(rows, exposure_status=exp_status),
                    "rows": rows,
                }
        finally:
            try:
                rt.shutdown()
            except Exception:
                pass
            try:
                LSR.shutdown_global_local_slm_runtimes()
            except Exception:
                pass
        post_arm_llama = set(_list_llama_pids()) - pre_llama
        assert len(post_arm_llama) == 0, f"Orphan llama after {arm_name}: {sorted(post_arm_llama)}"
        arms_results[arm_name] = {
            "config": {"model_key": mkey, "wire_format": wire_fmt, "recovery_mode": rec_mode, "runtime_profile": prof},
            "llama_peak_rss_mib": round(peak_llama_rss_mib, 2),
            "datasets": arm_ds,
        }

    active_sha_after = hashlib.sha256(active_model_path.read_bytes()).hexdigest()
    assert active_sha_before == active_sha_after, "active_model.json mutated!"

    paired_diffs: dict[str, Any] = {}
    for ds_name, _c, _e in datasets:
        r_h = arms_results["Arm_H_Stabilized"]["datasets"][ds_name]["rows"]
        r_nf = arms_results["Arm_H_NoFallback"]["datasets"][ds_name]["rows"]
        r_d = arms_results["Arm_D_Incumbent_AxoV10R_P8S"]["datasets"][ds_name]["rows"]
        paired_diffs[ds_name] = {
            "Arm_H_Stabilized_vs_Arm_H_NoFallback": _paired_diff(r_h, r_nf),
            "Arm_H_Stabilized_vs_Arm_D_Incumbent": _paired_diff(r_h, r_d),
        }

    out = {
        "schema": "workstream-i-model1-h2h/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "active_model_sha256_preserved": active_sha_after,
        "arms": arms_results,
        "paired_diffs": paired_diffs,
        "orphan_llama_after_all_arms": len(set(_list_llama_pids()) - pre_llama),
    }
    _assert_zero_paths(out, "workstream_i_model1_h2h.json")
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for arm_name, aobj in arms_results.items():
        print(f"=== {arm_name} (llama_peak_mib={aobj['llama_peak_rss_mib']}) ===")
        for ds_name, dobj in aobj["datasets"].items():
            s = dobj["summary"]
            print(
                f"  {ds_name}: pos={s['positive_served']}/{s['positive_total']} "
                f"neg_ref={s['negative_safe_refused']}/{s['negative_total']} "
                f"wrong_raw={s['wrong_served_raw']} wrong_sf={s['wrong_served_simfirst']} "
                f"slm_pos={s['slm_pos_served']} fb={s['wire_fallback_recovered_count']}/{s['wire_fallback_attempted_count']} "
                f"p50={s['latency_all_p50_ms']} p95={s['latency_all_p95_ms']} leaks={s['student_projection_leaks_count']}"
            )
    print(f"ORPHAN_LLAMA={out['orphan_llama_after_all_arms']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
