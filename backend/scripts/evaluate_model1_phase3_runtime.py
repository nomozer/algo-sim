# -*- coding: utf-8 -*-
"""Phase 3 Runtime, Concurrency, Adaptive Ctx, Overload & Linux 4c/4g Benchmark.

Measures across arms (`P2-C`, `P2-T`, `P3-R`, `P3-L`):
1. Windows separated workloads (no mixed-cache conflation):
   - `cold_start_unwarmed`
   - `warm_start_after_warmup` (`ctx=2048` on p2, `ctx=1536` on p3)
   - `parser_fast_path_only`: 32 fast-path prompts (0 SLM invocations)
   - `genuine_slm_cold_cache`: 24 genuine SLM prompts (`use_cache=False`, `cache_prompt=False`)
     recording per-case acceptance so common-success latency can be isolated from failure coverage
   - `prompt_cache_warm_slm`: 16 genuine SLM prompts (`use_cache=False`, `cache_prompt=True`)
   - `extraction_cache_hit`: 16 repeated calls through LocalSlmExtractionCache
   - `simulation_cache_hit`: 16 repeated `POST /api/analyze` requests through SQLite SimulationCache
   - `mixed_realistic_traffic`: 32 uncached (16 fast-path + 16 genuine SLM) at `c=1` and `c=4`
2. Genuine SLM-only concurrency sweep (`c=1, 2, 4, 8`, 3 reps x 8 reqs = 24/level):
   - Properly excludes `503 LOCAL_SLM_BUSY` and `504 LOCAL_SLM_TIMEOUT` from
     `successful_req_min` and `served_request_latency`.
   - Reports `attempted_req_min`, `successful_req_min`, `served_request_latency`,
     `rejected_request_latency`, `busy_rejected_503`, `timeout_504`, `queue_wait`.
3. Adaptive ctx (`1536 -> 2048 -> 3072`) & HTTP 400 `LOCAL_SLM_CONTEXT_OVERFLOW` detection + recovery.
4. Tight-deadline overload admission test + clean recovery.
5. Linux Docker `--cpus=4 --memory=4g --network none` Model1+DC benchmark (`P2-C`, `P3-R`, `P3-L`)
   comparing common-success latency separately from failure coverage and reporting cgroup memory peak.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any


os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    V9_CLOSURE_MODE,
    get_shared_local_slm_extraction_cache,
    run_local_slm_extraction,
)
import construction_worker_benchmark as CWB  # noqa: E402
from evaluate_model1_phase2_runtime import (  # noqa: E402
    _axoslm_home,
    _load_benchmark_prompts,
    _stats_ms,
    _tree_cpu_s,
    redact_path,
)


RUN_DIR = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-geometry-knowledge-expansion-adaptive-learning-optimization"
)
RESULTS_PATH = RUN_DIR / "MODEL1_PHASE3_RUNTIME_BENCHMARK.json"


def _arm_configs() -> dict[str, dict[str, Any]]:
    return {
        "P2-C": {
            "label": "Phase 2 P2-C Baseline (AxoV9, profile=p2, p2_closure=1, p3_expansion=0, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "1",
            "p3_expansion": "0",
            "wire_format": "v9_dict",
            "ctx_size": 2048,
            "do_warmup": True,
        },
        "P2-T": {
            "label": "Phase 2 P2-T Reference (AxoV10, profile=p2, p2_closure=1, p3_expansion=0, compact_tuple_v10)",
            "model_key": LSR.V10_EXPERIMENTAL_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "1",
            "p3_expansion": "0",
            "wire_format": "compact_tuple_v10",
            "ctx_size": 2048,
            "do_warmup": True,
        },
        "P3-R": {
            "label": "Phase 3 P3-R Runtime+Expansion (AxoV9, profile=p3, p2_closure=1, p3_expansion=1, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "p3",
            "p2_closure": "1",
            "p3_expansion": "1",
            "wire_format": "v9_dict",
            "ctx_size": 1536,
            "do_warmup": True,
        },
        "P3-L": {
            "label": "Phase 3 P3-L Learned+Expansion (AxoV10-R, profile=p3, p2_closure=1, p3_expansion=1, compact_tuple_v10)",
            "model_key": LSR.V10R_EXPERIMENTAL_MODEL_KEY,
            "runtime_profile": "p3",
            "p2_closure": "1",
            "p3_expansion": "1",
            "wire_format": "compact_tuple_v10",
            "ctx_size": 1536,
            "do_warmup": True,
        },
    }


def _apply_arm_env(cfg: dict[str, Any]) -> None:
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = cfg["runtime_profile"]
    os.environ["LOCAL_SLM_P2_CLOSURE"] = cfg["p2_closure"]
    os.environ["LOCAL_SLM_P3_EXPANSION"] = cfg["p3_expansion"]
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = cfg["wire_format"]
    os.environ["LOCAL_SLM_MODEL"] = cfg["model_key"]
    clear_local_geometry_parser_cache()


def _probe_adaptive_ctx_and_overflow(rt: LSR.LocalSlmRuntime, model_key: str, wf: str, sample_prompt: str) -> dict[str, Any]:
    """Probes live HTTP 400 LOCAL_SLM_CONTEXT_OVERFLOW detection + ctx ladder recovery."""
    # Construct a benign ~1750-token prompt that exceeds ctx=1536 and triggers real llama-server HTTP 400
    long_filler = " ".join(["Cho đoạn thẳng AB có độ dài bằng a."] * 220)
    messages = [
        {"role": "system", "content": "/no_think\nReturn JSON {\"status\":\"ok\"} only."},
        {"role": "user", "content": long_filler},
    ]
    overflow_detected = False
    overflow_reason = None
    overflow_status_code = None
    step_up_ok = False
    step_up_ctx = None
    post_recovery_ok = False

    try:
        rt.chat_completion_json(
            messages=messages,
            model_key=model_key,
            ctx_size=1536,
            max_tokens=32,
            temperature=0.0,
            cache_prompt=False,
        )
    except LSR.LocalSlmRuntimeError as exc:
        overflow_reason = exc.reason_code
        overflow_status_code = exc.status_code
        overflow_detected = exc.reason_code == "LOCAL_SLM_CONTEXT_OVERFLOW"

    if overflow_detected:
        try:
            res_up = rt.chat_completion_json(
                messages=messages,
                model_key=model_key,
                ctx_size=3072,
                max_tokens=32,
                temperature=0.0,
                cache_prompt=False,
            )
            step_up_ok = isinstance(res_up.parsed_json, dict) or bool(res_up.content)
            step_up_ctx = int((rt.status().get("active_ctx_size") or 3072))
        except Exception as exc:
            step_up_ok = False
            step_up_ctx = str(exc)

    rec = run_local_slm_extraction(
        sample_prompt,
        model_key=model_key,
        runtime=rt,
        allow_download=False,
        use_cache=False,
        allow_parser_reconcile=True,
        closure_mode=V9_CLOSURE_MODE,
        wire_format=wf,
    )
    post_recovery_ok = bool(rec.ok)
    return {
        "tested": True,
        "http_400_overflow_detected": overflow_detected,
        "overflow_reason_code": overflow_reason,
        "overflow_status_code": overflow_status_code,
        "step_up_3072_ok": step_up_ok,
        "step_up_active_ctx": step_up_ctx,
        "post_overflow_normal_extraction_ok": post_recovery_ok,
    }


def _benchmark_windows_arm(
    arm_name: str,
    cfg: dict[str, Any],
    fast_32: list[str],
    slm_24: list[str],
    *,
    quick: bool = False,
) -> dict[str, Any]:
    _apply_arm_env(cfg)
    model_key = cfg["model_key"]
    wf = cfg["wire_format"]

    try:
        spec = LSR.ensure_local_slm_provisioned(model_key=model_key, allow_download=False)
    except Exception as exc:
        return {"arm": arm_name, "status": "SKIPPED_MODEL_NOT_PROVISIONED", "error": f"{type(exc).__name__}: {exc}"}

    LSR.shutdown_global_local_slm_runtimes()
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    # 1. Cold start unwarmed
    rt_cold = LSR.LocalSlmRuntime()
    t0 = time.perf_counter()
    res_cold = run_local_slm_extraction(
        slm_24[0],
        model_key=model_key,
        runtime=rt_cold,
        allow_download=False,
        use_cache=False,
        cache_prompt=False,
        allow_parser_reconcile=True,
        closure_mode=V9_CLOSURE_MODE,
        wire_format=wf,
    )
    cold_unwarmed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    cold_server_load_ms = (res_cold.stage_timings_ms or {}).get("server_load_time_ms")
    rt_cold.shutdown()

    # 2. Warm start after warmup()
    rt_warm = LSR.LocalSlmRuntime()
    warmup_res = rt_warm.warmup(
        model_key=model_key,
        ctx_size=cfg["ctx_size"],
        allow_download=False,
        run_dummy_inference=True,
    )
    t0 = time.perf_counter()
    run_local_slm_extraction(
        slm_24[1],
        model_key=model_key,
        runtime=rt_warm,
        allow_download=False,
        use_cache=False,
        cache_prompt=False,
        allow_parser_reconcile=True,
        closure_mode=V9_CLOSURE_MODE,
        wire_format=wf,
    )
    warm_first_req_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    # 3. Parser fast path only (32 prompts, 0 SLM)
    fast_lats: list[float] = []
    fast_ok = 0
    for p in fast_32:
        clear_local_geometry_parser_cache()
        t_p = time.perf_counter()
        out = AIR.route_text_input(p, allow_live_ai=False, policy=pol)
        fast_lats.append((time.perf_counter() - t_p) * 1000.0)
        if str(out.status) == "SERVED":
            fast_ok += 1

    # 4. Genuine SLM cold cache (24 prompts, use_cache=False, cache_prompt=False)
    sampler = CWB.TreeSampler(os.getpid())
    sampler.start()
    cpu_before = _tree_cpu_s()
    slm_cold_e2e: list[float] = []
    slm_cold_inf: list[float] = []
    per_prompt_accepted: list[bool] = []
    ptoks: list[int] = []
    ctoks: list[int] = []
    toks_per_s: list[float] = []
    accepted = 0
    ctx_seen: list[int] = []
    t_all = time.perf_counter()

    n_slm = 12 if quick else 24
    for p in slm_24[:n_slm]:
        clear_local_geometry_parser_cache()
        t_s = time.perf_counter()
        ext = run_local_slm_extraction(
            p,
            model_key=model_key,
            runtime=rt_warm,
            allow_download=False,
            use_cache=False,
            cache_prompt=False,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=wf,
        )
        dt_ms = (time.perf_counter() - t_s) * 1000.0
        slm_cold_e2e.append(round(dt_ms, 2))
        st = ext.stage_timings_ms or {}
        slm_cold_inf.append(round(float(st.get("slm_inference_ms") or dt_ms), 2))
        if st.get("prompt_tokens"):
            ptoks.append(int(st["prompt_tokens"]))
        if st.get("completion_tokens"):
            ctoks.append(int(st["completion_tokens"]))
        if st.get("tokens_per_sec"):
            toks_per_s.append(float(st["tokens_per_sec"]))
        ok_case = bool(ext.ok)
        per_prompt_accepted.append(ok_case)
        if ok_case:
            accepted += 1
        ctx_seen.append(int(rt_warm.status().get("active_ctx_size") or 0))

    wall_slm_s = time.perf_counter() - t_all
    cpu_after = _tree_cpu_s()
    sampler.stop.set()
    sampler.join(timeout=2)
    cpu_per_req_ms = round(max(0.0, (cpu_after - cpu_before) * 1000.0) / max(1, n_slm), 2)
    llama_restart_count = int(rt_warm.status().get("crash_recovery_count", 0) or 0)

    # 5. Prompt-cache warm SLM (cache_prompt=True, use_cache=False)
    prompt_cache_inf: list[float] = []
    for p in slm_24[: min(16, n_slm)]:
        run_local_slm_extraction(
            p,
            model_key=model_key,
            runtime=rt_warm,
            allow_download=False,
            use_cache=False,
            cache_prompt=True,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=wf,
        )
        t_pc = time.perf_counter()
        ext_pc = run_local_slm_extraction(
            p,
            model_key=model_key,
            runtime=rt_warm,
            allow_download=False,
            use_cache=False,
            cache_prompt=True,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=wf,
        )
        prompt_cache_inf.append(
            float((ext_pc.stage_timings_ms or {}).get("slm_inference_ms") or ((time.perf_counter() - t_pc) * 1000.0))
        )

    # 6. Extraction cache hit
    LSR.shutdown_global_local_slm_runtimes()
    shared_rt = LSR.get_shared_local_slm_runtime()
    shared_rt.warmup(model_key=model_key, ctx_size=cfg["ctx_size"], allow_download=False, run_dummy_inference=True)
    get_shared_local_slm_extraction_cache().clear()
    run_local_slm_extraction(
        slm_24[0],
        model_key=model_key,
        allow_download=False,
        use_cache=True,
        allow_parser_reconcile=True,
        closure_mode=V9_CLOSURE_MODE,
        wire_format=wf,
    )
    ext_hit_lats: list[float] = []
    ext_cache_hits = 0
    for _ in range(16):
        t_eh = time.perf_counter()
        ex_h = run_local_slm_extraction(
            slm_24[0],
            model_key=model_key,
            allow_download=False,
            use_cache=True,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=wf,
        )
        ext_hit_lats.append((time.perf_counter() - t_eh) * 1000.0)
        if getattr(ex_h, "cache_hit", False):
            ext_cache_hits += 1
    shared_rt.shutdown()
    LSR.shutdown_global_local_slm_runtimes()

    # 7. Simulation cache hit in isolated child SQLite process
    sim_hit_lats: list[float] = []
    sim_cache_hits = 0
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdb:
        db_url = f"sqlite:///{(Path(tmpdb) / 'bench_sim.db').as_posix()}"
        sim_env = dict(os.environ)
        sim_env["DATABASE_URL"] = db_url
        sim_env["HYBRID_ROUTE_MODE"] = "local-only-scoped"
        sim_env["HYBRID_ROUTE_D_PREVIEW"] = "1"
        sim_env["ALLOW_LIVE_AI"] = "0"
        sim_env["GEMINI_API_KEY"] = ""
        sim_env["ALGOSIM_DISABLE_DOTENV"] = "1"
        sim_env["PYTHONPATH"] = str(BACKEND_DIR)
        sim_py = r'''
import json, secrets, sys, time
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.accounts import policy, service as accounts_service
from app.main import app
from app.persistence.classroom_models import UserAccountMeta
from app.persistence.db import SessionLocal

prompt = sys.argv[1]
with TestClient(app) as client:
    with SessionLocal() as db:
        u = accounts_service.create_user(db, email="bench_sim_p3@test.local", display_name="Bench P3", password=secrets.token_urlsafe(18), role=policy.Role.TEACHER)
        u.role = "admin"
        meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == u.id)).scalar_one_or_none()
        if meta is not None:
            meta.status = "active"
        tok = accounts_service.new_session(db, user_id=u.id).token
        db.commit()
    client.cookies.set("algosim_session", tok)
    hdrs = {"Origin": "http://localhost:3000"}
    body = {"input": {"type": "text", "content": prompt}}
    prime_r = client.post("/api/analyze", json=body, headers=hdrs)
    lats = []
    hits = 0
    for _ in range(16):
        t0 = time.perf_counter()
        r = client.post("/api/analyze", json=body, headers=hdrs)
        lats.append((time.perf_counter() - t0) * 1000.0)
        if r.status_code == 200 and (r.headers.get("X-Algosim-Cache") or "").lower() == "hit":
            hits += 1
    print(json.dumps({"prime_status": prime_r.status_code, "cache_hits": hits, "lats": lats}))
'''
        sp_res = subprocess.run(
            [sys.executable, "-c", sim_py, fast_32[0]],
            env=sim_env,
            capture_output=True,
            text=True,
            check=True,
        )
        raw_sim_line = [ln for ln in sp_res.stdout.splitlines() if ln.strip().startswith("{")][-1]
        sim_data = json.loads(raw_sim_line)
        sim_hit_lats = [float(x) for x in sim_data["lats"]]
        sim_cache_hits = int(sim_data["cache_hits"])

    # 8. Mixed realistic traffic (c=1 and c=4)
    mixed_prompts = [fast_32[i % len(fast_32)] if i % 2 == 0 else slm_24[(i // 2) % len(slm_24)] for i in range(16 if quick else 32)]
    mixed_res: dict[str, Any] = {}
    for mc in (1, 4):
        lats_m: list[float] = []
        m_served = 0
        m_lock = threading.Lock()
        t_m0 = time.perf_counter()

        def _do_mixed(pt: str) -> None:
            clear_local_geometry_parser_cache()
            t_req = time.perf_counter()
            out_m = AIR.route_text_input_local_slm(
                pt,
                model_key=model_key,
                strategy=None,
                closure_mode=V9_CLOSURE_MODE,
                normalizer_version="v4",
                policy=pol,
                use_cache=False,
                runtime=rt_warm,
            )
            dt_m = (time.perf_counter() - t_req) * 1000.0
            with m_lock:
                lats_m.append(dt_m)
                if str(out_m.status) == "SERVED":
                    nonlocal m_served
                    m_served += 1

        with ThreadPoolExecutor(max_workers=mc) as ex_pool:
            list(ex_pool.map(_do_mixed, mixed_prompts))
        wall_m = time.perf_counter() - t_m0
        mixed_res[f"c{mc}"] = {
            **_stats_ms(lats_m),
            "served": m_served,
            "total": len(mixed_prompts),
            "wall_s": round(wall_m, 3),
            "throughput_req_min": round(len(mixed_prompts) / max(1e-6, wall_m) * 60.0, 2),
        }

    # 9. Genuine SLM-only concurrency sweep (c=1, 2, 4, 8) - EXCLUDE 503/504 from served throughput & latency!
    conc_sweep: dict[str, Any] = {}
    reps = 2 if quick else 3
    per_rep_reqs = 8
    for c_lvl in (1, 2, 4, 8):
        rep_attempted_tp: list[float] = []
        rep_successful_tp: list[float] = []
        served_lats: list[float] = []
        rejected_lats: list[float] = []
        served_qwaits: list[float] = []
        served_total = 0
        busy_total = 0
        timeout_total = 0
        other_err_total = 0
        for rep_i in range(reps):
            batch_prompts = [slm_24[(rep_i * per_rep_reqs + j) % len(slm_24)] for j in range(per_rep_reqs)]
            loc_served_lats: list[float] = []
            loc_rejected_lats: list[float] = []
            loc_qwaits: list[float] = []
            loc_served_cnt = 0
            loc_busy_cnt = 0
            loc_to_cnt = 0
            loc_other_cnt = 0
            loc_lock = threading.Lock()
            t_rep0 = time.perf_counter()

            def _do_slm(pt: str) -> None:
                nonlocal loc_served_cnt, loc_busy_cnt, loc_to_cnt, loc_other_cnt
                t_r = time.perf_counter()
                try:
                    ext_c = run_local_slm_extraction(
                        pt,
                        model_key=model_key,
                        runtime=rt_warm,
                        allow_download=False,
                        use_cache=False,
                        cache_prompt=True,
                        allow_parser_reconcile=True,
                        closure_mode=V9_CLOSURE_MODE,
                        wire_format=wf,
                    )
                    dt = (time.perf_counter() - t_r) * 1000.0
                    st_c = ext_c.stage_timings_ms or {}
                    inf = float(st_c.get("slm_inference_ms") or dt)
                    qw = float(st_c.get("queue_wait_ms") if st_c.get("queue_wait_ms") is not None else max(0.0, dt - inf))
                    with loc_lock:
                        loc_served_lats.append(dt)
                        loc_qwaits.append(qw)
                        loc_served_cnt += 1
                except LSR.LocalSlmRuntimeError as exc:
                    dt = (time.perf_counter() - t_r) * 1000.0
                    with loc_lock:
                        loc_rejected_lats.append(dt)
                        if exc.reason_code == "LOCAL_SLM_BUSY":
                            loc_busy_cnt += 1
                        elif exc.reason_code == "LOCAL_SLM_TIMEOUT":
                            loc_to_cnt += 1
                        else:
                            loc_other_cnt += 1

            with ThreadPoolExecutor(max_workers=c_lvl) as pool:
                list(pool.map(_do_slm, batch_prompts))
            wall_rep = time.perf_counter() - t_rep0
            rep_attempted_tp.append(per_rep_reqs / max(1e-6, wall_rep) * 60.0)
            rep_successful_tp.append(loc_served_cnt / max(1e-6, wall_rep) * 60.0)
            served_lats.extend(loc_served_lats)
            rejected_lats.extend(loc_rejected_lats)
            served_qwaits.extend(loc_qwaits)
            served_total += loc_served_cnt
            busy_total += loc_busy_cnt
            timeout_total += loc_to_cnt
            other_err_total += loc_other_cnt

        conc_sweep[f"c{c_lvl}"] = {
            "clients": c_lvl,
            "reps": reps,
            "requests_total": reps * per_rep_reqs,
            "served_count": served_total,
            "busy_rejected_503": busy_total,
            "timeout_504": timeout_total,
            "other_errors": other_err_total,
            "attempted_req_min_mean": round(float(statistics.mean(rep_attempted_tp)), 2),
            "attempted_req_min_stdev": round(float(statistics.stdev(rep_attempted_tp)) if len(rep_attempted_tp) >= 2 else 0.0, 2),
            "successful_req_min_mean": round(float(statistics.mean(rep_successful_tp)), 2),
            "successful_req_min_stdev": round(float(statistics.stdev(rep_successful_tp)) if len(rep_successful_tp) >= 2 else 0.0, 2),
            "served_request_latency": _stats_ms(served_lats),
            "rejected_request_latency": _stats_ms(rejected_lats),
            "queue_wait_served": _stats_ms(served_qwaits),
        }

    # 10. Tight-deadline overload admission test (both p2 & p3 profiles)
    dl_busy = 0
    dl_timeout = 0
    dl_ok = 0
    dl_lock = threading.Lock()
    tight_dl = time.perf_counter() + 4.5

    def _do_overload(i: int) -> None:
        nonlocal dl_ok, dl_busy, dl_timeout
        try:
            run_local_slm_extraction(
                slm_24[i % len(slm_24)],
                model_key=model_key,
                runtime=rt_warm,
                allow_download=False,
                use_cache=False,
                allow_parser_reconcile=True,
                closure_mode=V9_CLOSURE_MODE,
                wire_format=wf,
                deadline_monotonic=tight_dl,
            )
            with dl_lock:
                dl_ok += 1
        except LSR.LocalSlmRuntimeError as exc:
            with dl_lock:
                if exc.reason_code == "LOCAL_SLM_BUSY":
                    dl_busy += 1
                elif exc.reason_code == "LOCAL_SLM_TIMEOUT":
                    dl_timeout += 1

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(_do_overload, range(10)))
    rec_ext = run_local_slm_extraction(
        slm_24[0],
        model_key=model_key,
        runtime=rt_warm,
        allow_download=False,
        use_cache=False,
        allow_parser_reconcile=True,
        closure_mode=V9_CLOSURE_MODE,
        wire_format=wf,
    )
    overload_res = {
        "tested": True,
        "submitted": 10,
        "completed_ok": dl_ok,
        "rejected_503_local_slm_busy": dl_busy,
        "rejected_504_local_slm_timeout": dl_timeout,
        "post_overload_recovery_ok": bool(rec_ext.ok),
    }

    # 11. Adaptive ctx & HTTP 400 overflow probe (profile=p3 arms)
    adaptive_overflow_probe = (
        _probe_adaptive_ctx_and_overflow(rt_warm, model_key, wf, slm_24[0])
        if cfg["runtime_profile"] == "p3"
        else {"tested": False}
    )

    rt_warm.shutdown()
    LSR.shutdown_global_local_slm_runtimes()

    return {
        "arm": arm_name,
        "config": cfg,
        "model_path": redact_path(spec.model_path),
        "model_sha256": spec.model_spec.sha256,
        "model_size_bytes": int(spec.model_path.stat().st_size),
        "workloads": {
            "cold_start_unwarmed": {
                "cold_e2e_ms": cold_unwarmed_ms,
                "server_load_time_ms": cold_server_load_ms,
            },
            "warm_start_after_warmup": {
                "warmup": warmup_res,
                "first_request_after_warmup_ms": warm_first_req_ms,
            },
            "parser_fast_path_only": {
                "served": fast_ok,
                "total": len(fast_32),
                **_stats_ms(fast_lats),
            },
            "genuine_slm_cold_cache": {
                "accepted": accepted,
                "total": n_slm,
                "wall_s": round(wall_slm_s, 3),
                "throughput_req_min": round(accepted / max(1e-6, wall_slm_s) * 60.0, 2),
                "per_prompt_accepted": per_prompt_accepted,
                "per_prompt_inf_ms": slm_cold_inf,
                "per_prompt_e2e_ms": slm_cold_e2e,
                "e2e": _stats_ms(slm_cold_e2e),
                "inference": _stats_ms(slm_cold_inf),
                "avg_prompt_tokens": round(statistics.mean(ptoks), 1) if ptoks else 0.0,
                "avg_completion_tokens": round(statistics.mean(ctoks), 1) if ctoks else 0.0,
                "mean_tok_per_sec": round(statistics.mean(toks_per_s), 2) if toks_per_s else 0.0,
                "max_eff_ctx_active": max(ctx_seen) if ctx_seen else 0,
                "server_restarts": llama_restart_count,
            },
            "prompt_cache_warm_slm": {"inference": _stats_ms(prompt_cache_inf)},
            "extraction_cache_hit": {"cache_hits": ext_cache_hits, "total": 16, **_stats_ms(ext_hit_lats)},
            "simulation_cache_hit": {"cache_hits": sim_cache_hits, "total": 16, **_stats_ms(sim_hit_lats)},
            "mixed_realistic_traffic": mixed_res,
        },
        "genuine_slm_concurrency_sweep": conc_sweep,
        "overload_admission_test": overload_res,
        "adaptive_ctx_and_overflow_probe": adaptive_overflow_probe,
        "resource_footprint": {
            "cpu_time_per_req_ms": cpu_per_req_ms,
            "peak_combined_tree_ws_mib": round(sampler.peak_sum, 2),
            "model_size_bytes": int(spec.model_path.stat().st_size),
        },
    }


def _benchmark_linux_4c4g(arms: list[str], fast_32: list[str], slm_24: list[str]) -> dict[str, Any]:
    """Runs isolated `--cpus=4 --memory=4g --network none` Linux container benchmarks."""
    linux_prov = LSR.ensure_local_slm_provisioned(allow_download=True, platform_name="ubuntu-x64")

    probe = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], capture_output=True, text=True)
    if probe.returncode != 0:
        subprocess.run(["docker", "desktop", "start", "--timeout", "45"], capture_output=True, text=True)
        probe = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], capture_output=True, text=True)
    if probe.returncode != 0:
        return {
            "status": "BLOCKED_DOCKER_DAEMON_UNAVAILABLE",
            "linux_runtime_preprovisioned": True,
            "linux_runtime_sha256": linux_prov.runtime_spec.sha256,
            "linux_runtime_path": redact_path(linux_prov.server_executable),
            "diagnostic_error": (probe.stderr or probe.stdout or "docker daemon unreachable").strip(),
        }

    img_tag = "algosim-phase2-bench:local"
    build_s = 0.0
    if subprocess.run(["docker", "image", "inspect", img_tag], capture_output=True, text=True).returncode != 0:
        img_tag = "algosim-phase3-bench:local"
        if subprocess.run(["docker", "image", "inspect", img_tag], capture_output=True, text=True).returncode != 0:
            tb0 = time.perf_counter()
            bld = subprocess.run(
                ["docker", "build", "-t", img_tag, "-f", "backend/Dockerfile", "backend"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            build_s = round(time.perf_counter() - tb0, 2)
            if bld.returncode != 0:
                return {"status": "DOCKER_BUILD_FAILED", "error": bld.stderr[-1500:]}

    axo_home = _axoslm_home()
    cfgs = _arm_configs()
    linux_arms: dict[str, Any] = {}

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tp = Path(tmpdir)
        (tp / "prompts.json").write_text(json.dumps({"fast": fast_32, "slm": slm_24}, ensure_ascii=False), encoding="utf-8")
        inner_py = r'''
import json, os, pathlib, sys, time, secrets
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["HYBRID_ROUTE_D_PREVIEW"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["DATABASE_URL"] = "sqlite:////tmp/linux_bench.db"
os.environ["LOCAL_SLM_CACHE_DIR"] = "/tmp/slm_cache"
if "/app" not in sys.path:
    sys.path.insert(0, "/app")


def cgroup_peak_mib():
    for p in ("/sys/fs/cgroup/memory.peak", "/sys/fs/cgroup/memory/memory.max_usage_in_bytes"):
        if pathlib.Path(p).exists():
            return round(int(pathlib.Path(p).read_text().strip()) / (1024 * 1024), 2)
    return None


def proc_tree_cpu_s():
    tot = 0.0
    clk = os.sysconf("SC_CLK_TCK")
    for d in pathlib.Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                f = (d / "stat").read_text().rsplit(")", 1)[1].split()
                tot += (int(f[11]) + int(f[12])) / clk
            except Exception:
                pass
    return tot


def _main() -> None:
    ro_root = pathlib.Path("/tmp/axo-slm")
    rw_root = pathlib.Path("/tmp/slm_cache")
    (rw_root / "logs").mkdir(parents=True, exist_ok=True)
    (rw_root / "runtime").mkdir(parents=True, exist_ok=True)
    for sub in ("models", "archives", "active_model.json"):
        if (ro_root / sub).exists() and not (rw_root / sub).exists():
            os.symlink(str(ro_root / sub), str(rw_root / sub))

    from fastapi.testclient import TestClient
    from sqlalchemy import select
    from app.accounts import policy, service as accounts_service
    from app.main import app
    from app.persistence.classroom_models import UserAccountMeta
    from app.persistence.db import SessionLocal, SimulationCache
    from app.ai import local_slm_runtime as LSR
    from app.ai.local_slm_extractor import get_shared_local_slm_extraction_cache
    from app.simulation.construction import worker_pool

    LSR.ensure_local_slm_provisioned(model_key=os.environ.get("LOCAL_SLM_MODEL"), allow_download=False)
    prompts = json.loads(pathlib.Path("/tmp/io/prompts.json").read_text(encoding="utf-8"))
    with TestClient(app) as client:
        with SessionLocal() as db:
            u = accounts_service.create_user(db, email="linux_p3@test.local", display_name="Linux P3", password=secrets.token_urlsafe(18), role=policy.Role.TEACHER)
            u.role = "admin"
            meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == u.id)).scalar_one_or_none()
            if meta is not None:
                meta.status = "active"
            tok = accounts_service.new_session(db, user_id=u.id).token
            db.commit()
        client.cookies.set("algosim_session", tok)
        hdrs = {"Origin": "http://localhost:3000"}

        t0 = time.perf_counter()
        r0 = client.post("/api/analyze", json={"input": {"type": "text", "content": prompts["slm"][0]}}, headers=hdrs)
        cold_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        with SessionLocal() as _s:
            _s.query(SimulationCache).delete()
            _s.commit()
        get_shared_local_slm_extraction_cache().clear()

        parser_lats = []
        for p in prompts["fast"][:32]:
            ts = time.perf_counter()
            client.post("/api/analyze", json={"input": {"type": "text", "content": p}}, headers=hdrs)
            parser_lats.append(round((time.perf_counter() - ts) * 1000.0, 2))

        cpu0 = proc_tree_cpu_s()
        slm_lats = []
        slm_statuses = []
        slm_ok = 0
        slm_inv = 0
        dc_attached = 0
        for p in prompts["slm"][:24]:
            ts = time.perf_counter()
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": p}}, headers=hdrs)
            slm_lats.append(round((time.perf_counter() - ts) * 1000.0, 2))
            st_str = f"HTTP_{r.status_code}"
            if r.status_code == 200:
                b = r.json()
                rd = b.get("route_d") or {}
                st_str = str(rd.get("status") or "UNKNOWN")
                if st_str == "SERVED":
                    slm_ok += 1
                if "SLM" in str(rd.get("extraction_mode") or "").upper() or (rd.get("slm_grounding_envelope") or {}).get("slm_invoked") is True:
                    slm_inv += 1
                dc = (b.get("envelope") or {}).get("dynamic_construction") or {}
                if dc.get("answer_agreement") == "EQUIVALENT" or (dc.get("plans_count") or 0) >= 1 or dc.get("status") == "APPLIED":
                    dc_attached += 1
            slm_statuses.append(st_str)
        cpu1 = proc_tree_cpu_s()

        cache_lats = []
        for _ in range(16):
            ts = time.perf_counter()
            client.post("/api/analyze", json={"input": {"type": "text", "content": prompts["fast"][0]}}, headers=hdrs)
            cache_lats.append(round((time.perf_counter() - ts) * 1000.0, 2))

    LSR.shutdown_global_local_slm_runtimes()
    worker_pool.shutdown()
    print(json.dumps({
        "cold_start_ms": cold_ms,
        "cold_http": r0.status_code,
        "parser_plus_dc_32": parser_lats,
        "model1_plus_dc_24": slm_lats,
        "model1_plus_dc_statuses_24": slm_statuses,
        "model1_plus_dc_served": slm_ok,
        "slm_invoked_count": slm_inv,
        "dc_attached": dc_attached,
        "cache_hit_16": cache_lats,
        "cpu_time_per_slm_req_ms": round(max(0.0, (cpu1 - cpu0) * 1000.0) / 24.0, 2),
        "cgroup_memory_peak_mib": cgroup_peak_mib(),
    }, ensure_ascii=False))


if __name__ == "__main__":
    _main()
'''
        (tp / "bench.py").write_text(inner_py, encoding="utf-8")

        for arm in arms:
            cfg = cfgs[arm]
            try:
                LSR.ensure_local_slm_provisioned(model_key=cfg["model_key"], allow_download=False)
            except Exception as exc:
                linux_arms[arm] = {"status": "SKIPPED_MODEL_NOT_PROVISIONED", "error": str(exc)}
                continue
            cname = f"algosim_p3_{arm.lower().replace('-', '_')}"
            subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
            cmd = [
                "docker", "run", "--rm", "--name", cname,
                "--cpus=4", "--memory=4g", "--network", "none",
                "-v", f"{axo_home}:/tmp/axo-slm:ro",
                "-v", f"{REPO_ROOT / 'backend/app'}:/app/app:ro",
                "-v", f"{tp}:/tmp/io",
                "-e", "PYTHONPATH=/app",
                "-e", "LOCAL_SLM_CACHE_DIR=/tmp/slm_cache",
                "-e", f"LOCAL_SLM_MODEL={cfg['model_key']}",
                "-e", f"LOCAL_SLM_RUNTIME_PROFILE={cfg['runtime_profile']}",
                "-e", f"LOCAL_SLM_P2_CLOSURE={cfg['p2_closure']}",
                "-e", f"LOCAL_SLM_P3_EXPANSION={cfg['p3_expansion']}",
                "-e", f"LOCAL_SLM_WIRE_FORMAT={cfg['wire_format']}",
                img_tag,
                "python", "/tmp/io/bench.py",
            ]
            run_p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
            subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
            if run_p.returncode != 0:
                linux_arms[arm] = {"status": "FAILED", "stderr": run_p.stderr[-1200:], "stdout": run_p.stdout[-800:]}
                continue
            raw_line = [ln for ln in run_p.stdout.splitlines() if ln.strip().startswith("{")][-1]
            parsed = json.loads(raw_line)
            parsed["parser_plus_dc_32_stats"] = _stats_ms(parsed["parser_plus_dc_32"])
            parsed["model1_plus_dc_all24_stats"] = _stats_ms(parsed["model1_plus_dc_24"])
            parsed["cache_hit_16_stats"] = _stats_ms(parsed["cache_hit_16"])
            linux_arms[arm] = {"status": "OK", **parsed}

    # Compute common-success latency across all OK Linux arms (separating latency from failure coverage!)
    ok_linux = [a for a, v in linux_arms.items() if v.get("status") == "OK"]
    common_ok_indices: list[int] = []
    if ok_linux:
        for i in range(len(slm_24)):
            if all((linux_arms[a].get("model1_plus_dc_statuses_24") or [])[i : i + 1] == ["SERVED"] for a in ok_linux):
                common_ok_indices.append(i)
        for a in ok_linux:
            lats_i = [linux_arms[a]["model1_plus_dc_24"][i] for i in common_ok_indices]
            linux_arms[a]["common_success_24_stats"] = _stats_ms(lats_i)

    return {
        "status": "OK",
        "docker_server": probe.stdout.strip(),
        "docker_image": img_tag,
        "docker_build_s": build_s,
        "common_success_indices_count": len(common_ok_indices),
        "common_success_indices": common_ok_indices,
        "arms": linux_arms,
    }


def _annotate_windows_common_success(win_res: dict[str, Any]) -> dict[str, Any]:
    ok_arms = [a for a, v in win_res.items() if isinstance(v, dict) and "workloads" in v]
    if not ok_arms:
        return {}
    n = min(len(win_res[a]["workloads"]["genuine_slm_cold_cache"].get("per_prompt_accepted", [])) for a in ok_arms)
    common_idx = [
        i for i in range(n)
        if all(win_res[a]["workloads"]["genuine_slm_cold_cache"]["per_prompt_accepted"][i] for a in ok_arms)
    ]
    summary: dict[str, Any] = {}
    for a in ok_arms:
        g = win_res[a]["workloads"]["genuine_slm_cold_cache"]
        inf_common = [g["per_prompt_inf_ms"][i] for i in common_idx]
        e2e_common = [g["per_prompt_e2e_ms"][i] for i in common_idx]
        summary[a] = {
            "common_n": len(common_idx),
            "common_inf": _stats_ms(inf_common),
            "common_e2e": _stats_ms(e2e_common),
        }
    return {"common_success_indices": common_idx, "by_arm": summary}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--windows-only", action="store_true")
    parser.add_argument("--linux-only", action="store_true")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--arms", default="P2-C,P2-T,P3-R,P3-L")
    parser.add_argument("--linux-arms", default="P2-C,P3-R,P3-L")
    args = parser.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    linux_arms = [a.strip() for a in args.linux_arms.split(",") if a.strip()]
    fast_32, slm_24 = _load_benchmark_prompts()
    cfgs = _arm_configs()

    import re

    def _sanitize_obj(v: Any) -> Any:
        if isinstance(v, dict):
            return {k: _sanitize_obj(val) for k, val in v.items()}
        if isinstance(v, list):
            return [_sanitize_obj(val) for val in v]
        if isinstance(v, str):
            s = redact_path(v)
            s = re.sub(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/]+[\\/]+AppData[\\/]+Local[\\/]+axo-slm", "<LOCALAPPDATA>/axo-slm", s, flags=re.IGNORECASE)
            s = re.sub(r"[A-Za-z]:[\\/]+Documents[\\/]+projects[\\/]+algo-sim", "<REPO_ROOT>", s, flags=re.IGNORECASE)
            return s
        return v

    def _write_report(rep: dict[str, Any]) -> None:
        clean = _sanitize_obj(rep)
        raw_json = json.dumps(clean, ensure_ascii=False, indent=2) + "\n"
        if "C:\\Users" in raw_json or "D:\\Documents" in raw_json or "C:/Users" in raw_json or "D:/Documents" in raw_json:
            raise AssertionError("Unredacted local path leaked into Phase 3 runtime benchmark JSON!")
        RESULTS_PATH.write_text(raw_json, encoding="utf-8")

    if args.linux_only and RESULTS_PATH.exists():
        report: dict[str, Any] = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        report["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
        report["linux_arms_requested"] = linux_arms
    else:
        report = {
            "schema_version": "axo-model1-phase3-runtime-benchmark/1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "arms_requested": arms,
            "linux_arms_requested": linux_arms,
            "windows_benchmarks": {},
            "windows_common_success_slm": {},
            "linux_docker_4c4g_benchmark": {},
        }

    if not args.linux_only:
        for arm in arms:
            if arm not in cfgs:
                raise ValueError(f"Unknown arm: {arm}")
            print(f"[Windows P3 Runtime Bench] Running arm={arm} ...", flush=True)
            report["windows_benchmarks"][arm] = _benchmark_windows_arm(arm, cfgs[arm], fast_32, slm_24, quick=args.quick)
            print(f"[Windows P3 Runtime Bench] Completed arm={arm}", flush=True)
        report["windows_common_success_slm"] = _annotate_windows_common_success(report["windows_benchmarks"])
        _write_report(report)

    if not args.windows_only:
        print("[Linux 4c/4g P3 Bench] Checking Docker & pre-provisioning ubuntu-x64 runtime...", flush=True)
        report["linux_docker_4c4g_benchmark"] = _benchmark_linux_4c4g(linux_arms, fast_32, slm_24)
        print(f"[Linux 4c/4g P3 Bench] status={report['linux_docker_4c4g_benchmark'].get('status')}", flush=True)
        _write_report(report)

    print(f"[SAVED] {RESULTS_PATH.relative_to(REPO_ROOT).as_posix()}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
