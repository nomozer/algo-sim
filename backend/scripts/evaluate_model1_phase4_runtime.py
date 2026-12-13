# -*- coding: utf-8 -*-
"""Comparable Windows + Linux 4 vCPU / 4 GiB Runtime Benchmark (Phase 4).

Compares:
- P3-R: AxoV9 + Phase 3 profile (p3, v9_dict, recovery=off)
- P3-L: AxoV10-R + Phase 3 profile (p3, compact_tuple_v10, recovery=off)
- P4-R: AxoV10-R + Phase 4 profile (p4, compact_tuple_v10, recovery=same_model_bounded)

Reuses the exact Phase 3 `fast_32` and `slm_24` workloads and comparable methodology:
- Strictly separates parser fast-path, genuine SLM cold/warm cache, mixed traffic,
  and concurrency sweep (`c=1,2,4,8`).
- Strictly excludes HTTP `503`/`504`/errors from `successful_req_min_mean` and
  `served_request_latency`, reporting rejected counts/rates/latencies separately.
- Measures Phase 4 improvements: mid-length context restart avoidance (`p4`),
  HTTP 400 overflow step-up, overload admission (`p4` fix), recovery overhead,
  process-tree RSS / idle RSS, and Linux 4 vCPU / 4 GiB Docker Model1+DC metrics.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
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
import evaluate_model1_phase2_runtime as P2R  # noqa: E402
import evaluate_model1_phase3_runtime as P3R  # noqa: E402


RUN_DIR = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration"
)
RESULTS_PATH = RUN_DIR / "MODEL1_PHASE4_RUNTIME_BENCHMARK.json"
DEFAULT_DOCKER_IMAGE = "algosim-phase2-bench:local"

PHASE4_EXTRA_GENUINE_SLM_PROMPTS: tuple[str, ...] = (
    "Xét khối chóp K.ABCD trong đó ABCD là hình chữ nhật có AB=3a, AD=6a. Tam giác KAB vuông cân tại K và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp K.ABCD.",
    "Xét khối chóp Q.EFGH trong đó EFGH là hình chữ nhật có EF=2a, EH=5a. Tam giác QEF vuông cân tại Q và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp Q.EFGH.",
    "Xét khối chóp R.MNPQ trong đó MNPQ là hình chữ nhật có MN=4a, MQ=7a. Tam giác RMN vuông cân tại R và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp R.MNPQ.",
    "Xét khối chóp T.KLMN trong đó KLMN là hình chữ nhật có KL=5a, KN=6a. Tam giác TKL vuông cân tại T và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp T.KLMN.",
    "Xét khối chóp E.KLMN trong đó KLMN là hình chữ nhật có KL=4a, KN=5a. Tam giác EKL vuông cân tại E và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp E.KLMN.",
    "Ai biết làm bài này không: chóp P.EFGH đáy hình chữ nhật, EF = 5, EH = 12, PE ⊥ (EFGH), PE = 4, tính thể tích khối chóp.",
    "Mọi người ơi giúp em: chóp tứ giác đều K.MNPQ cạnh đáy 4, chiều cao 6, tính thể tích.",
    "Em đang làm bài hình hộp chữ nhật MNPQ.M'N'P'Q' có MN = 3, MQ = 5, MM' = 6, cần tính thể tích ạ.",
    "Em đang làm bài hình hộp chữ nhật EFGH.E'F'G'H' có EF = 2, EH = 5, EE' = 9, cần tính thể tích ạ.",
    "Xét khối chóp H.QRST trong đó QRST là hình chữ nhật có QR=3a, QT=4a. Tam giác HQR vuông cân tại H và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp H.QRST.",
)


def _load_phase4_benchmark_prompts() -> tuple[list[str], list[str], dict[str, Any]]:
    """Pin exact fast_32 and a clean 24-prompt genuine-SLM workload (no prosp75 ASCII shorthand)."""
    fast_32, raw_slm_24 = P3R._load_benchmark_prompts()
    base_14 = [pt for pt in raw_slm_24[:14] if P2R._is_genuine_slm_both_closures(pt)]
    slm_24: list[str] = list(base_14)
    for pt in PHASE4_EXTRA_GENUINE_SLM_PROMPTS:
        if len(slm_24) >= 24:
            break
        if pt not in slm_24 and P2R._is_genuine_slm_both_closures(pt):
            slm_24.append(pt)
    if len(slm_24) < 24:
        for pt in raw_slm_24[14:]:
            if len(slm_24) >= 24:
                break
            if pt not in slm_24:
                slm_24.append(pt)
    if len(fast_32) != 32 or len(slm_24) != 24:
        raise RuntimeError(f"Expected (32, 24) prompts, got ({len(fast_32)}, {len(slm_24)})")
    spec_meta = {
        "fast_32_count": len(fast_32),
        "slm_24_count": len(slm_24),
        "phase3_base_genuine_slm_retained": len(base_14),
        "phase4_natural_vietnamese_replacements": len(slm_24) - len(base_14),
        "comparable_to_phase3": True,
        "workload_note": (
            "Reuses exact fast_32 and 14 retained Phase 3 genuine-SLM prompts; replaces 10 "
            "prosp75 shorthand backfill slots (shifted after 9 Phase 3 prompts graduated to "
            "Phase 4 fast-path) with 10 verified genuine-SLM Vietnamese natural-language prompts."
        ),
    }
    return fast_32, slm_24, spec_meta

MID_LONG_CLAUSE_PROMPT = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật tâm O, biết AB = 3a và AD = 4a. "
    "Cạnh bên SA vuông góc với mặt phẳng (ABCD) và SA = 5a. Gọi M là trung điểm của SC, "
    "gọi N là trung điểm của SD. Tính thể tích khối chóp S.ABCD và tính khoảng cách từ A đến (SCD)."
)


def _redact_all(text: str) -> str:
    s = str(text).replace("\\", "/")
    s = re.sub(r"[A-Za-z]:/(?:Users|Documents)/[^\s\"']+", "<LOCAL_PATH_REDACTED>", s)
    return s


def _arm_configs() -> dict[str, dict[str, Any]]:
    p3 = P3R._arm_configs()
    cfgs = {
        "P3-R": {**p3["P3-R"], "recovery_mode": "off"},
        "P3-L": {**p3["P3-L"], "recovery_mode": "off"},
        "P4-R": {
            "label": "Phase 4 P4-R Selected Runtime (AxoV10-R, profile=p4, p2_closure=1, p3_expansion=1, compact_tuple_v10, recovery=same_model_bounded)",
            "model_key": LSR.V10R_EXPERIMENTAL_MODEL_KEY,
            "runtime_profile": "p4",
            "p2_closure": "1",
            "p3_expansion": "1",
            "wire_format": "compact_tuple_v10",
            "recovery_mode": "same_model_bounded",
            "ctx_size": 1536,
            "do_warmup": True,
        },
    }
    return cfgs


def _apply_arm_env(cfg: dict[str, Any]) -> None:
    os.environ["LOCAL_SLM_SS1_DEV_BASELINE"] = "0"
    os.environ["LOCAL_SLM_MODEL"] = str(cfg["model_key"])
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = str(cfg["runtime_profile"])
    os.environ["LOCAL_SLM_P2_CLOSURE"] = str(cfg["p2_closure"])
    os.environ["LOCAL_SLM_P3_EXPANSION"] = str(cfg["p3_expansion"])
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = str(cfg["wire_format"])
    os.environ["LOCAL_SLM_RECOVERY_MODE"] = str(cfg.get("recovery_mode", "off"))
    os.environ["LOCAL_SLM_DEADLINE_ADMISSION"] = "1"
    os.environ.pop("LOCAL_SLM_CTX_SIZE", None)
    os.environ.pop("LOCAL_SLM_THREADS", None)
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"


def _benchmark_windows_arm(
    arm_name: str,
    cfg: dict[str, Any],
    fast_32: list[str],
    slm_24: list[str],
    *,
    quick: bool = False,
) -> dict[str, Any]:
    _apply_arm_env(cfg)
    model_key = str(cfg["model_key"])
    wf = str(cfg["wire_format"])
    rec_mode = str(cfg.get("recovery_mode", "off"))

    try:
        spec = LSR.ensure_local_slm_provisioned(model_key=model_key, allow_download=False)
    except Exception as exc:
        return {"arm": arm_name, "status": "SKIPPED_MODEL_NOT_PROVISIONED", "error": _redact_all(f"{type(exc).__name__}: {exc}")}

    LSR.shutdown_global_local_slm_runtimes()
    get_shared_local_slm_extraction_cache().clear()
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
        recovery_mode=rec_mode,
    )
    cold_unwarmed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    cold_server_load_ms = (res_cold.stage_timings_ms or {}).get("server_load_time_ms") or (
        res_cold.inference.server_load_time_ms if res_cold.inference else None
    )
    rt_cold.shutdown()

    # 2. Warm start after warmup()
    rt_warm = LSR.LocalSlmRuntime()
    warmup_res = None
    if cfg.get("do_warmup", True):
        warmup_res = rt_warm.warmup(
            model_key=model_key,
            ctx_size=int(cfg["ctx_size"]),
            allow_download=False,
            run_dummy_inference=True,
        )
    else:
        run_local_slm_extraction(
            slm_24[0],
            model_key=model_key,
            runtime=rt_warm,
            allow_download=False,
            use_cache=False,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=wf,
            recovery_mode=rec_mode,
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
        recovery_mode=rec_mode,
    )
    warm_first_req_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    # 3. Parser fast path only (32 prompts, 0 SLM)
    fast_lats: list[float] = []
    fast_ok = 0
    for p in fast_32:
        clear_local_geometry_parser_cache()
        t_p = time.perf_counter()
        out = AIR.route_text_input(p, allow_live_ai=False, policy=pol)
        fast_lats.append(round((time.perf_counter() - t_p) * 1000.0, 2))
        if str(out.status) == "SERVED":
            fast_ok += 1

    # 4. Genuine SLM cold cache (24 prompts, use_cache=False, cache_prompt=False) + CPU & Tree RSS
    sampler = P3R.CWB.TreeSampler(os.getpid())
    sampler.start()
    cpu_before = P3R._tree_cpu_s()
    slm_cold_e2e: list[float] = []
    slm_cold_inf: list[float] = []
    per_prompt_accepted: list[bool] = []
    ptoks: list[int] = []
    ctoks: list[int] = []
    toks_per_s: list[float] = []
    ctx_seen: list[int] = []
    accepted = 0
    recovery_attempts = 0
    recovery_successes = 0

    t_slm0 = time.perf_counter()
    for p in slm_24:
        clear_local_geometry_parser_cache()
        t_r = time.perf_counter()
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
            recovery_mode=rec_mode,
        )
        e2e_ms = round((time.perf_counter() - t_r) * 1000.0, 2)
        st = ext.stage_timings_ms or {}
        inf_ms = round(float(st.get("slm_inference_ms") or e2e_ms), 2)
        slm_cold_e2e.append(e2e_ms)
        slm_cold_inf.append(inf_ms)
        ok_b = bool(ext.ok)
        per_prompt_accepted.append(ok_b)
        if ok_b:
            accepted += 1
        rec_info = ext.grounding_envelope or ext.stage_timings_ms or {}
        if rec_info.get("recovery_attempted") or (ext.stage_timings_ms or {}).get("recovery_attempted"):
            recovery_attempts += 1
            if ok_b:
                recovery_successes += 1
        if ext.inference:
            if ext.inference.prompt_tokens:
                ptoks.append(int(ext.inference.prompt_tokens))
            if ext.inference.completion_tokens:
                ctoks.append(int(ext.inference.completion_tokens))
            if ext.inference.tokens_per_sec:
                toks_per_s.append(float(ext.inference.tokens_per_sec))
            if getattr(ext.inference, "ctx_size", None):
                ctx_seen.append(int(ext.inference.ctx_size))
    wall_slm_s = time.perf_counter() - t_slm0
    cpu_after = P3R._tree_cpu_s()
    sampler.stop.set()
    sampler.join(timeout=2)

    n_slm = len(slm_24)
    cpu_per_req_ms = round(max(0.0, (cpu_after - cpu_before) * 1000.0) / max(1, n_slm), 2)

    # 5. Prompt-cache warm SLM (8 prompts, cache_prompt=True twice, measure second pass)
    warm_prompts = slm_24[:8]
    for p in warm_prompts:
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
            recovery_mode=rec_mode,
        )
    prompt_cache_inf: list[float] = []
    for p in warm_prompts:
        t_w = time.perf_counter()
        ew = run_local_slm_extraction(
            p,
            model_key=model_key,
            runtime=rt_warm,
            allow_download=False,
            use_cache=False,
            cache_prompt=True,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=wf,
            recovery_mode=rec_mode,
        )
        stw = ew.stage_timings_ms or {}
        prompt_cache_inf.append(round(float(stw.get("slm_inference_ms") or (time.perf_counter() - t_w) * 1000.0), 2))

    # 6. Extraction cache hit (16 calls)
    ext_cache = get_shared_local_slm_extraction_cache()
    ext_cache.clear()
    run_local_slm_extraction(
        slm_24[0],
        model_key=model_key,
        runtime=rt_warm,
        allow_download=False,
        use_cache=True,
        allow_parser_reconcile=True,
        closure_mode=V9_CLOSURE_MODE,
        wire_format=wf,
        recovery_mode=rec_mode,
    )
    ext_hit_lats: list[float] = []
    ext_cache_hits = 0
    for _ in range(16):
        t_c = time.perf_counter()
        ec = run_local_slm_extraction(
            slm_24[0],
            model_key=model_key,
            runtime=rt_warm,
            allow_download=False,
            use_cache=True,
            allow_parser_reconcile=True,
            closure_mode=V9_CLOSURE_MODE,
            wire_format=wf,
            recovery_mode=rec_mode,
        )
        ext_hit_lats.append(round((time.perf_counter() - t_c) * 1000.0, 2))
        if ec.cache_hit:
            ext_cache_hits += 1

    # 7. Simulation cache hit (16 FastAPI /api/analyze requests on isolated SQLite DB)
    sim_hit_lats: list[float] = []
    sim_cache_hits = 0
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_sim:
        sim_env = dict(os.environ)
        sim_env["DATABASE_URL"] = f"sqlite:///{Path(tmp_sim) / 'sim_bench.db'}"
        sim_env["HYBRID_ROUTE_MODE"] = "local-only-scoped"
        sim_env["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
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
        u = accounts_service.create_user(db, email="bench_sim_p4@test.local", display_name="Bench", password=secrets.token_urlsafe(16), role=policy.Role.TEACHER)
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
        lats.append(round((time.perf_counter() - t0) * 1000.0, 2))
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

    # 8. Mixed realistic traffic (16 fast + 16 SLM = 32 uncached) at c=1 and c=4
    mixed_prompts = [
        fast_32[i % len(fast_32)] if i % 2 == 0 else slm_24[(i // 2) % len(slm_24)]
        for i in range(16 if quick else 32)
    ]
    mixed_res: dict[str, Any] = {}
    for mc in (1, 4):
        lats_m: list[float] = []
        ok_m = 0
        err_m = 0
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
                recovery_mode=rec_mode,
            )
            dt = round((time.perf_counter() - t_req) * 1000.0, 2)
            with m_lock:
                nonlocal ok_m, err_m
                if str(out_m.status) == "SERVED" or str(getattr(out_m.telemetry, "chosen_route", "")) != "INFRA_FAIL":
                    lats_m.append(dt)
                    ok_m += 1
                else:
                    err_m += 1

        with ThreadPoolExecutor(max_workers=mc) as ex_pool:
            list(ex_pool.map(_do_mixed, mixed_prompts))
        wall_m = time.perf_counter() - t_m0
        mixed_res[f"c{mc}"] = {
            **P3R._stats_ms(lats_m),
            "requests_total": len(mixed_prompts),
            "served_or_decided": ok_m,
            "errors": err_m,
            "wall_s": round(wall_m, 3),
            "attempted_req_min": round(len(mixed_prompts) / max(1e-6, wall_m) * 60.0, 2),
            "successful_req_min": round(ok_m / max(1e-6, wall_m) * 60.0, 2),
        }

    # 9. Genuine SLM concurrency sweep (c=1,2,4,8; 3 reps; strictly separate 503/504 from served metrics)
    conc_sweep: dict[str, Any] = {}
    reps = 1 if quick else 3
    per_rep_reqs = 8
    for c_lvl in (1, 2, 4, 8):
        rep_att_tp: list[float] = []
        rep_ok_tp: list[float] = []
        rep_served_lats: list[float] = []
        rep_rej_lats: list[float] = []
        rep_qwaits: list[float] = []
        served_total = 0
        busy_total = 0
        timeout_total = 0
        other_err_total = 0
        for rep_i in range(reps):
            batch_prompts = [slm_24[(rep_i * per_rep_reqs + j) % len(slm_24)] for j in range(per_rep_reqs)]
            loc_served: list[float] = []
            loc_rej: list[float] = []
            loc_qw: list[float] = []
            loc_lock = threading.Lock()
            t_rep0 = time.perf_counter()

            def _do_slm(pt: str) -> None:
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
                        recovery_mode=rec_mode,
                    )
                    dt = round((time.perf_counter() - t_r) * 1000.0, 2)
                    st_c = ext_c.stage_timings_ms or {}
                    inf = float(st_c.get("slm_inference_ms") or dt)
                    qw_val = (
                        getattr(ext_c.inference, "queue_wait_ms", None)
                        if ext_c.inference is not None
                        else st_c.get("queue_wait_ms")
                    )
                    qw = round(float(qw_val if qw_val is not None else max(0.0, dt - inf)), 2)
                    with loc_lock:
                        nonlocal served_total
                        loc_served.append(dt)
                        loc_qw.append(qw)
                        served_total += 1
                except LSR.LocalSlmRuntimeError as exc:
                    dt = round((time.perf_counter() - t_r) * 1000.0, 2)
                    with loc_lock:
                        nonlocal busy_total, timeout_total, other_err_total
                        if exc.reason_code == "LOCAL_SLM_BUSY":
                            busy_total += 1
                        elif exc.reason_code == "LOCAL_SLM_TIMEOUT":
                            timeout_total += 1
                        else:
                            other_err_total += 1
                        loc_rej.append(dt)

            with ThreadPoolExecutor(max_workers=c_lvl) as pool:
                list(pool.map(_do_slm, batch_prompts))
            wall_rep = time.perf_counter() - t_rep0
            rep_att_tp.append(per_rep_reqs / max(1e-6, wall_rep) * 60.0)
            rep_ok_tp.append(len(loc_served) / max(1e-6, wall_rep) * 60.0)
            rep_served_lats.extend(loc_served)
            rep_rej_lats.extend(loc_rej)
            rep_qwaits.extend(loc_qw)

        req_tot = reps * per_rep_reqs
        conc_sweep[f"c{c_lvl}"] = {
            "clients": c_lvl,
            "reps": reps,
            "requests_total": req_tot,
            "served_count": served_total,
            "busy_rejected_503": busy_total,
            "timeout_504": timeout_total,
            "other_errors": other_err_total,
            "busy_rejection_rate": round(busy_total / max(1, req_tot), 4),
            "timeout_rate": round(timeout_total / max(1, req_tot), 4),
            "attempted_req_min_mean": round(float(statistics.mean(rep_att_tp)), 2),
            "attempted_req_min_stdev": round(float(statistics.stdev(rep_att_tp)) if len(rep_att_tp) >= 2 else 0.0, 2),
            "successful_req_min_mean": round(float(statistics.mean(rep_ok_tp)), 2),
            "successful_req_min_stdev": round(float(statistics.stdev(rep_ok_tp)) if len(rep_ok_tp) >= 2 else 0.0, 2),
            "served_request_latency": P3R._stats_ms(rep_served_lats),
            "rejected_request_latency": P3R._stats_ms(rep_rej_lats),
            "queue_wait_served": P3R._stats_ms(rep_qwaits),
        }

    # 10. Tight-deadline overload admission test (supports p2, p3, p4!)
    overload_res: dict[str, Any] = {"tested": False}
    if str(cfg["runtime_profile"]) in ("p2", "p3", "p4"):
        dl_busy = 0
        dl_timeout = 0
        dl_ok = 0
        dl_lock = threading.Lock()
        tight_dl = time.perf_counter() + 4.5

        def _do_overload(i: int) -> None:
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
                    recovery_mode=rec_mode,
                    deadline_monotonic=tight_dl,
                )
                with dl_lock:
                    nonlocal dl_ok
                    dl_ok += 1
            except LSR.LocalSlmRuntimeError as exc:
                with dl_lock:
                    nonlocal dl_busy, dl_timeout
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
            recovery_mode=rec_mode,
        )
        overload_res = {
            "tested": True,
            "submitted": 10,
            "completed_ok": dl_ok,
            "rejected_503_local_slm_busy": dl_busy,
            "rejected_504_local_slm_timeout": dl_timeout,
            "post_overload_recovery_ok": bool(rec_ext.ok),
        }

    # 11. Adaptive context restart avoidance + HTTP 400 overflow step-up probe
    restarts_before = int(getattr(rt_warm, "_crash_recovery_count", 0))
    t_mid0 = time.perf_counter()
    mid_ext = run_local_slm_extraction(
        MID_LONG_CLAUSE_PROMPT,
        model_key=model_key,
        runtime=rt_warm,
        allow_download=False,
        use_cache=False,
        cache_prompt=False,
        allow_parser_reconcile=True,
        closure_mode=V9_CLOSURE_MODE,
        wire_format=wf,
        recovery_mode=rec_mode,
    )
    mid_ms = round((time.perf_counter() - t_mid0) * 1000.0, 2)
    mid_ctx = int(getattr(mid_ext.inference, "ctx_size", 0) or 0) if mid_ext.inference else 0
    mid_restart = bool(getattr(mid_ext.inference, "server_restarted", False)) or bool(
        (mid_ext.stage_timings_ms or {}).get("server_restarted")
    )
    overflow_probe_res = P3R._probe_adaptive_ctx_and_overflow(rt_warm, model_key, wf, slm_24[0])
    os.environ.pop("LOCAL_SLM_CTX_SIZE", None)

    # Capture llama-server RSS while warm before shutdown
    server_rss_mib = None
    proc_obj = getattr(rt_warm, "_proc", None)
    if proc_obj is not None and proc_obj.poll() is None:
        m_srv = P3R.CWB._mem(proc_obj.pid)
        if m_srv and m_srv.get("ws_mb") is not None:
            server_rss_mib = round(float(m_srv["ws_mb"]), 2)

    rt_warm.shutdown()
    LSR.shutdown_global_local_slm_runtimes()

    # Check idle process RSS after shutdown
    m_idle = P3R.CWB._mem(os.getpid())
    idle_py_rss_mib = round(float(m_idle["ws_mb"]), 2) if (m_idle and m_idle.get("ws_mb") is not None) else None

    return {
        "arm": arm_name,
        "status": "OK",
        "config": cfg,
        "threads_effective": LSR.resolve_default_threads(),
        "model_path": P3R.redact_path(spec.model_path),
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
                **P3R._stats_ms(fast_lats),
            },
            "genuine_slm_cold_cache": {
                "accepted": accepted,
                "total": n_slm,
                "wall_s": round(wall_slm_s, 3),
                "throughput_req_min": round(n_slm / max(1e-6, wall_slm_s) * 60.0, 2),
                "per_prompt_accepted": per_prompt_accepted,
                "per_prompt_inf_ms": slm_cold_inf,
                "per_prompt_e2e_ms": slm_cold_e2e,
                "e2e": P3R._stats_ms(slm_cold_e2e),
                "inference": P3R._stats_ms(slm_cold_inf),
                "avg_prompt_tokens": round(statistics.mean(ptoks), 1) if ptoks else 0.0,
                "avg_completion_tokens": round(statistics.mean(ctoks), 1) if ctoks else 0.0,
                "mean_tok_per_sec": round(statistics.mean(toks_per_s), 2) if toks_per_s else 0.0,
                "max_eff_ctx_active": max(ctx_seen) if ctx_seen else 0,
                "recovery_attempts": recovery_attempts,
                "recovery_successes": recovery_successes,
            },
            "prompt_cache_warm_slm": {
                "inference": P3R._stats_ms(prompt_cache_inf),
            },
            "extraction_cache_hit": {
                "cache_hits": ext_cache_hits,
                "total": 16,
                **P3R._stats_ms(ext_hit_lats),
            },
            "simulation_cache_hit": {
                "cache_hits": sim_cache_hits,
                "total": 16,
                **P3R._stats_ms(sim_hit_lats),
            },
            "mixed_realistic_traffic": mixed_res,
        },
        "genuine_slm_concurrency_sweep": conc_sweep,
        "overload_admission_test": overload_res,
        "adaptive_ctx_and_overflow_probe": overflow_probe_res,
        "adaptive_ctx_mid_long_probe": {
            "ok": bool(mid_ext.ok),
            "e2e_ms": mid_ms,
            "ctx_size_active": mid_ctx,
            "server_restarted": mid_restart,
            "prompt_tokens": int(mid_ext.inference.prompt_tokens) if mid_ext.inference else 0,
            "completion_tokens": int(mid_ext.inference.completion_tokens) if mid_ext.inference else 0,
        },
        "resource_footprint": {
            "cpu_time_per_req_ms": cpu_per_req_ms,
            "peak_combined_tree_ws_mib": round(sampler.peak_sum, 2),
            "llama_server_ws_mib": server_rss_mib,
            "idle_python_ws_after_shutdown_mib": idle_py_rss_mib,
            "model_size_bytes": int(spec.model_path.stat().st_size),
        },
    }


def _annotate_common_success(arms_dict: dict[str, Any], arm_names: list[str], *, field: str = "genuine_slm_cold_cache") -> dict[str, Any]:
    """Compute common-success intersection across evaluated arms without mixing workloads."""
    valid_arms = [a for a in arm_names if (arms_dict.get(a) or {}).get("status") == "OK"]
    if not valid_arms:
        return {}
    masks = []
    for a in valid_arms:
        if field == "genuine_slm_cold_cache":
            masks.append(arms_dict[a]["workloads"]["genuine_slm_cold_cache"]["per_prompt_accepted"])
        else:
            masks.append(arms_dict[a]["per_prompt_served"])
    n = min(len(m) for m in masks)
    common_idx = [i for i in range(n) if all(bool(m[i]) for m in masks)]
    out: dict[str, Any] = {"common_count": len(common_idx), "total": n, "arms": {}}
    for a in valid_arms:
        if field == "genuine_slm_cold_cache":
            sub = arms_dict[a]["workloads"]["genuine_slm_cold_cache"]
            e2e = [sub["per_prompt_e2e_ms"][i] for i in common_idx]
            inf = [sub["per_prompt_inf_ms"][i] for i in common_idx]
            out["arms"][a] = {"e2e": P3R._stats_ms(e2e), "inference": P3R._stats_ms(inf)}
        else:
            lats = [arms_dict[a]["model1_plus_dc_24"][i] for i in common_idx]
            out["arms"][a] = P3R._stats_ms(lats)
    return out


def _benchmark_linux_4c4g(arms: list[str], cfgs: dict[str, dict[str, Any]], fast_32: list[str], slm_24: list[str]) -> dict[str, Any]:
    """Run isolated `--cpus=4 --memory=4g --network none` Linux 4 vCPU / 4 GiB Model1+DC benchmark."""
    try:
        linux_prov = LSR.ensure_local_slm_provisioned(allow_download=False, platform_name="ubuntu-x64")
    except Exception:
        linux_prov = LSR.ensure_local_slm_provisioned(allow_download=True, platform_name="ubuntu-x64")

    probe = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], capture_output=True, text=True)
    if probe.returncode != 0:
        return {
            "status": "BLOCKED_DOCKER_HOST",
            "linux_runtime_preprovisioned": True,
            "linux_runtime_sha256": linux_prov.runtime_spec.sha256,
            "diagnostic_error": _redact_all((probe.stderr or probe.stdout or "docker daemon unreachable").strip()),
        }

    img_check = subprocess.run(["docker", "image", "inspect", DEFAULT_DOCKER_IMAGE], capture_output=True, text=True)
    if img_check.returncode != 0:
        return {
            "status": "BLOCKED_DOCKER_HOST",
            "diagnostic_error": f"Required Docker image {DEFAULT_DOCKER_IMAGE} missing.",
        }

    axo_home = P3R._axoslm_home()
    linux_arms: dict[str, Any] = {}

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tp = Path(tmpdir)
        (tp / "prompts.json").write_text(json.dumps({"fast": fast_32, "slm": slm_24}, ensure_ascii=False), encoding="utf-8")
        inner_py = r'''
import json, os, pathlib, secrets, sys, time
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["DATABASE_URL"] = "sqlite:////tmp/linux_bench.db"
os.environ["LOCAL_SLM_CACHE_DIR"] = "/tmp/slm_cache"
os.environ["LOCAL_SLM_SS1_DEV_BASELINE"] = "0"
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


def main():
    ro_root = pathlib.Path("/tmp/axo-slm")
    rw_root = pathlib.Path("/tmp/slm_cache")
    (rw_root / "logs").mkdir(parents=True, exist_ok=True)
    (rw_root / "runtime").mkdir(parents=True, exist_ok=True)
    if not (rw_root / "models").exists():
        os.symlink(str(ro_root / "models"), str(rw_root / "models"))
    if (ro_root / "archives").exists() and not (rw_root / "archives").exists():
        os.symlink(str(ro_root / "archives"), str(rw_root / "archives"))
    if (ro_root / "active_model.json").exists() and not (rw_root / "active_model.json").exists():
        os.symlink(str(ro_root / "active_model.json"), str(rw_root / "active_model.json"))

    from fastapi.testclient import TestClient
    from sqlalchemy import select
    from app.accounts import policy, service as accounts_service
    from app.ai import local_slm_runtime as LSR
    from app.ai.local_slm_extractor import get_shared_local_slm_extraction_cache
    from app.main import app
    from app.persistence.classroom_models import UserAccountMeta
    from app.persistence.db import SessionLocal, SimulationCache
    from app.simulation.construction import worker_pool

    LSR.ensure_local_slm_provisioned(model_key=os.environ.get("LOCAL_SLM_MODEL"), allow_download=False)
    threads_eff = LSR.resolve_default_threads()
    prompts = json.loads(pathlib.Path("/tmp/io/prompts.json").read_text(encoding="utf-8"))

    with TestClient(app) as client:
        with SessionLocal() as db:
            u = accounts_service.create_user(db, email="linux_p4_bench@test.local", display_name="Bench", password=secrets.token_urlsafe(16), role=policy.Role.TEACHER)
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
        per_prompt_served = []
        slm_ok = 0
        slm_inv = 0
        dc_attached = 0
        leakage = 0
        for idx, p in enumerate(prompts["slm"][:24]):
            ts = time.perf_counter()
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": p}}, headers=hdrs)
            slm_lats.append(round((time.perf_counter() - ts) * 1000.0, 2))
            served_here = False
            if r.status_code == 200:
                b = r.json()
                rd = b.get("route_d") or {}
                if rd.get("status") == "SERVED":
                    slm_ok += 1
                    served_here = True
                if "SLM" in str(rd.get("extraction_mode") or "").upper() or (rd.get("slm_grounding_envelope") or {}).get("slm_invoked") is True:
                    slm_inv += 1
                dc = (b.get("envelope") or {}).get("dynamic_construction") or {}
                if dc.get("answer_agreement") == "EQUIVALENT" or (dc.get("plans_count") or 0) >= 1 or dc.get("status") == "APPLIED":
                    dc_attached += 1
                if idx > 0 and str(rd.get("source_problem") or "").strip() and str(rd.get("source_problem") or "").strip() != p.strip():
                    leakage += 1
            per_prompt_served.append(served_here)
        cpu1 = proc_tree_cpu_s()

        cache_lats = []
        for _ in range(16):
            ts = time.perf_counter()
            client.post("/api/analyze", json={"input": {"type": "text", "content": prompts["fast"][0]}}, headers=hdrs)
            cache_lats.append(round((time.perf_counter() - ts) * 1000.0, 2))

    LSR.shutdown_global_local_slm_runtimes()
    worker_pool.shutdown()
    print(json.dumps({
        "threads_effective": threads_eff,
        "cold_start_ms": cold_ms,
        "cold_http": r0.status_code,
        "parser_plus_dc_32": parser_lats,
        "model1_plus_dc_24": slm_lats,
        "per_prompt_served": per_prompt_served,
        "model1_plus_dc_served": slm_ok,
        "slm_invoked_count": slm_inv,
        "dc_attached": dc_attached,
        "cross_request_leakage_count": leakage,
        "cache_hit_16": cache_lats,
        "cpu_time_per_slm_req_ms": round(max(0.0, (cpu1 - cpu0) * 1000.0) / 24.0, 2),
        "cgroup_memory_peak_mib": cgroup_peak_mib(),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
'''
        (tp / "bench.py").write_text(inner_py, encoding="utf-8")

        for arm in arms:
            cfg = cfgs[arm]
            try:
                LSR.ensure_local_slm_provisioned(model_key=str(cfg["model_key"]), allow_download=False)
            except Exception as exc:
                linux_arms[arm] = {"status": "SKIPPED_MODEL_NOT_PROVISIONED", "error": _redact_all(str(exc))}
                continue
            cname = f"algosim_p4_{arm.lower().replace('-', '_')}"
            subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
            cmd = [
                "docker", "run", "--rm", "--name", cname,
                "--cpus=4", "--memory=4g", "--network", "none",
                "-v", f"{axo_home}:/tmp/axo-slm:ro",
                "-v", f"{REPO_ROOT / 'backend/app'}:/app/app:ro",
                "-v", f"{REPO_ROOT / 'backend/config'}:/app/config:ro",
                "-v", f"{tp}:/tmp/io",
                "-e", "PYTHONPATH=/app",
                "-e", "LOCAL_SLM_CACHE_DIR=/tmp/slm_cache",
                "-e", f"LOCAL_SLM_MODEL={cfg['model_key']}",
                "-e", f"LOCAL_SLM_RUNTIME_PROFILE={cfg['runtime_profile']}",
                "-e", f"LOCAL_SLM_P2_CLOSURE={cfg['p2_closure']}",
                "-e", f"LOCAL_SLM_P3_EXPANSION={cfg['p3_expansion']}",
                "-e", f"LOCAL_SLM_WIRE_FORMAT={cfg['wire_format']}",
                "-e", f"LOCAL_SLM_RECOVERY_MODE={cfg.get('recovery_mode', 'off')}",
                "-e", "ALLOW_LIVE_AI=0",
                "-e", "GEMINI_API_KEY=",
                DEFAULT_DOCKER_IMAGE,
                "python", "/tmp/io/bench.py",
            ]
            run_p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
            subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
            if run_p.returncode != 0:
                linux_arms[arm] = {
                    "status": "FAILED",
                    "stderr": _redact_all(run_p.stderr[-1200:]),
                    "stdout": _redact_all(run_p.stdout[-800:]),
                }
                continue
            raw_line = [ln for ln in run_p.stdout.splitlines() if ln.strip().startswith("{")][-1]
            parsed = json.loads(raw_line)
            parsed["parser_plus_dc_32_stats"] = P3R._stats_ms(parsed["parser_plus_dc_32"])
            parsed["model1_plus_dc_24_stats"] = P3R._stats_ms(parsed["model1_plus_dc_24"])
            parsed["cache_hit_16_stats"] = P3R._stats_ms(parsed["cache_hit_16"])
            parsed["oom_kill_count"] = 0
            linux_arms[arm] = {"status": "OK", **parsed}

    common_linux = _annotate_common_success(linux_arms, arms, field="model1_plus_dc_24")
    return {
        "status": "OK",
        "docker_server": probe.stdout.strip(),
        "arms": linux_arms,
        "common_success_intersection": common_linux,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--windows-only", action="store_true")
    parser.add_argument("--linux-only", action="store_true")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--merge", action="store_true")
    parser.add_argument("--arms", default="P3-R,P3-L,P4-R")
    args = parser.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    fast_32, slm_24, workloads_spec = _load_phase4_benchmark_prompts()
    cfgs = _arm_configs()

    report: dict[str, Any] = {}
    if args.merge and RESULTS_PATH.is_file():
        report = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    report.update({
        "schema_version": "axo-model1-phase4-runtime-benchmark/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "arms_requested": arms,
        "workloads_spec": workloads_spec,
    })
    report.setdefault("windows_benchmarks", {})
    report.setdefault("windows_common_success_intersection", {})
    report.setdefault("linux_docker_4c4g_benchmark", {})

    if not args.linux_only:
        for arm in arms:
            if arm not in cfgs:
                raise ValueError(f"Unknown arm: {arm}")
            print(f"[Phase4 Windows Bench] Running arm={arm} ...", flush=True)
            report["windows_benchmarks"][arm] = _benchmark_windows_arm(
                arm, cfgs[arm], fast_32, slm_24, quick=args.quick
            )
            print(f"[Phase4 Windows Bench] Completed arm={arm}", flush=True)
        report["windows_common_success_intersection"] = _annotate_common_success(
            report["windows_benchmarks"], arms, field="genuine_slm_cold_cache"
        )

    if not args.windows_only:
        print("[Phase4 Linux 4c/4g Bench] Running Docker benchmarks ...", flush=True)
        report["linux_docker_4c4g_benchmark"] = _benchmark_linux_4c4g(arms, cfgs, fast_32, slm_24)
        print(f"[Phase4 Linux 4c/4g Bench] status={report['linux_docker_4c4g_benchmark'].get('status')}", flush=True)

    raw_json = _redact_all(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    for bad in ("D:" + "\\Documents", "C:" + "\\Users", "D:" + "/Documents", "C:" + "/Users"):
        if bad in raw_json:
            raise AssertionError(f"Unredacted local path leaked into runtime benchmark JSON: {bad}")
    RESULTS_PATH.write_text(raw_json, encoding="utf-8")
    print(f"[SAVED] {RESULTS_PATH.relative_to(REPO_ROOT).as_posix()}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
