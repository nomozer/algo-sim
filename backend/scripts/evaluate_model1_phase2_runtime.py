# -*- coding: utf-8 -*-
"""Phase E & F — Separated Runtime, Concurrency, Overload & Linux 4c/4g Benchmark.

Measures across arms (`B0`, `B3`, `P2-C`, `P2-T`):
1. Windows 8 separated workloads (no mixed-cache conflation):
   - `cold_start_unwarmed`: fresh LocalSlmRuntime -> spawn + load + 1st inference
   - `warm_start_after_warmup`: fresh LocalSlmRuntime -> warmup() + 1st request
   - `parser_fast_path_only`: 32 fast-path prompts (0 SLM invocations)
   - `genuine_slm_cold_cache`: 24 genuine SLM prompts (use_cache=False, cache_prompt=False),
     recording p50/p95 inf & e2e ms, tok/s, tokens, ctx telemetry, restarts, CPU time/req, Peak WS
   - `prompt_cache_warm_slm`: 24 genuine SLM prompts (use_cache=False, cache_prompt=True)
   - `extraction_cache_hit`: 16 repeated calls through LocalSlmExtractionCache
   - `simulation_cache_hit`: 16 repeated POST /api/analyze requests through SQLite SimulationCache
   - `mixed_realistic_traffic`: 32 uncached (16 fast-path + 16 genuine SLM) at c=1 and c=4
2. Genuine SLM-only concurrency sweep (`c=1, 2, 4, 8`, 3 repetitions each, zero cache hits)
   recording mean ± stdev req/min, p50/p95 ms, queue_wait_ms, busy 503 rate; plus
   tight-deadline bounded admission test verifying `503 LOCAL_SLM_BUSY` + clean recovery.
3. Resource footprint: TreeSampler peak combined WS (backend + llama-server), CPU time/req,
   and exact GGUF model sizes.
4. Linux Docker `--cpus=4 --memory=4g --network none` Model 1 + Dynamic Construction benchmark
   using pre-provisioned `LLAMA_CPP_LINUX_X64_RUNTIME_SPEC` (no download inside container).
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import math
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

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    V9_CLOSURE_MODE,
    get_shared_local_slm_extraction_cache,
    run_local_slm_extraction,
)
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
import construction_worker_benchmark as CWB  # noqa: E402


RUN_DIR = resolve_script_out_dir(f"model1-generalization-corrective-runtime-optimization", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
RESULTS_PATH = RUN_DIR / "MODEL1_PHASE2_RUNTIME_BENCHMARK.json"
D144_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-default-adoption/LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json"
LFA_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-first-cutover-completion/LOCAL_FIRST_ACCEPTANCE_MANIFEST.json"
PROSP_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_24_MODEL1_CASES.json"
PROSP75_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
UNSEEN_150_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/SLM_V9_UNSEEN_MANIFEST.json"
LFCA120_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-first-cutover-acceptance/inputs/prospective_manifest.json"
LFCA80_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-first-cutover-acceptance/inputs/postfix_confirmation_manifest.json"


def _axoslm_home() -> Path:
    c = LSR.resolve_local_slm_cache_dir()
    return c if (c / "models").exists() or c.name == "axo-slm" else c.parent


def redact_path(p: str | Path) -> str:
    s = str(p).replace("\\", "/")
    home_s = str(_axoslm_home()).replace("\\", "/")
    repo_s = str(REPO_ROOT).replace("\\", "/")
    if s.lower().startswith(home_s.lower()):
        return "<LOCALAPPDATA>/axo-slm" + s[len(home_s):]
    if s.lower().startswith(repo_s.lower()):
        return "<REPO_ROOT>" + s[len(repo_s):]
    return s


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil((p / 100.0) * len(s))) - 1))
    return round(float(s[idx]), 2)


def _stats_ms(vals: list[float]) -> dict[str, Any]:
    if not vals:
        return {"n": 0, "p50_ms": 0.0, "p95_ms": 0.0, "mean_ms": 0.0, "stdev_ms": 0.0}
    return {
        "n": len(vals),
        "p50_ms": _pct(vals, 50),
        "p95_ms": _pct(vals, 95),
        "mean_ms": round(float(statistics.mean(vals)), 2),
        "stdev_ms": round(float(statistics.stdev(vals)) if len(vals) >= 2 else 0.0, 2),
    }


def _arm_configs() -> dict[str, dict[str, Any]]:
    return {
        "B0": {
            "label": "Phase 1 B0 (AxoV9, profile=b0, closure=0, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "b0",
            "p2_closure": "0",
            "wire_format": "v9_dict",
            "ctx_size": None,
            "do_warmup": False,
        },
        "B3": {
            "label": "Phase 1 B3 (AxoV9, profile=b2, closure=0, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "b2",
            "p2_closure": "0",
            "wire_format": "v9_dict",
            "ctx_size": 1536,
            "do_warmup": False,
        },
        "P2-C": {
            "label": "Phase 2 P2-C (AxoV9, profile=p2, closure=1, v9_dict)",
            "model_key": LSR.V9_LOCAL_SLM_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "1",
            "wire_format": "v9_dict",
            "ctx_size": 2048,
            "do_warmup": True,
        },
        "P2-T": {
            "label": "Phase 2 P2-T (AxoV10, profile=p2, closure=1, compact_tuple_v10)",
            "model_key": LSR.V10_EXPERIMENTAL_MODEL_KEY,
            "runtime_profile": "p2",
            "p2_closure": "1",
            "wire_format": "compact_tuple_v10",
            "ctx_size": 2048,
            "do_warmup": True,
        },
    }


def _apply_arm_env(cfg: dict[str, Any]) -> None:
    os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = cfg["runtime_profile"]
    os.environ["LOCAL_SLM_P2_CLOSURE"] = cfg["p2_closure"]
    os.environ["LOCAL_SLM_WIRE_FORMAT"] = cfg["wire_format"]
    os.environ["LOCAL_SLM_MODEL"] = cfg["model_key"]


def _is_genuine_slm_both_closures(pt: str) -> bool:
    """True only if raw & v4-normalized polyhedral prompts require SLM (no parser or curved fast-path) under P2_CLOSURE=0 & 1."""
    from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally
    from app.ai.local_geometry_parser import (
        LOCAL_PARSE_AMBIGUOUS,
        LOCAL_PARSE_COMPLETE,
        parse_geometry_problem_locally,
    )

    p_raw = parse_geometry_problem_locally(pt)
    if p_raw.status in (LOCAL_PARSE_COMPLETE, LOCAL_PARSE_AMBIGUOUS) or getattr(p_raw, "error_code", None) == "GATE_OUT_OF_SCOPE":
        return False
    if try_lower_curved_or_hosted_sphere_locally(pt, p_raw) is not None:
        return False
    prev = os.environ.get("LOCAL_SLM_P2_CLOSURE")
    try:
        for cl in ("0", "1"):
            os.environ["LOCAL_SLM_P2_CLOSURE"] = cl
            norm_pt = normalize_for_slm_grounding(pt, normalizer_version="v4").canonical_text
            p_norm = parse_geometry_problem_locally(norm_pt)
            if p_norm.status in (LOCAL_PARSE_COMPLETE, LOCAL_PARSE_AMBIGUOUS) or getattr(p_norm, "error_code", None) == "GATE_OUT_OF_SCOPE":
                return False
            if try_lower_curved_or_hosted_sphere_locally(norm_pt, p_norm) is not None:
                return False
    finally:
        if prev is None:
            os.environ.pop("LOCAL_SLM_P2_CLOSURE", None)
        else:
            os.environ["LOCAL_SLM_P2_CLOSURE"] = prev
    return True


def _load_benchmark_prompts() -> tuple[list[str], list[str]]:
    """Returns deterministic (fast_path_prompts_32, genuine_slm_prompts_24)."""
    d144 = json.loads(D144_PATH.read_text(encoding="utf-8"))["cases"]
    prosp = json.loads(PROSP_PATH.read_text(encoding="utf-8"))["cases"]
    lfa = json.loads(LFA_PATH.read_text(encoding="utf-8"))["strata"]["natural_gemini_fallback"]
    unseen_pos = [
        r for r in json.loads(UNSEEN_150_PATH.read_text(encoding="utf-8"))["cases"] if r.get("kind") == "positive"
    ]
    lfca120_pos = json.loads(LFCA120_PATH.read_text(encoding="utf-8")).get("valid_cases") or []
    lfca80_pos = json.loads(LFCA80_PATH.read_text(encoding="utf-8")).get("valid_cases") or []
    from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally
    from evaluate_phase_i_runtime_and_concurrency import SLM_VARIANTS

    fast: list[str] = []
    slm: list[str] = []

    for c in d144 + prosp:
        if c.get("expected_status") != "SERVED":
            continue
        pt = str(c.get("problem_text") or "").strip()
        if not pt:
            continue
        if parse_geometry_problem_locally(pt).status == LOCAL_PARSE_COMPLETE:
            if len(fast) < 32 and pt not in fast:
                fast.append(pt)
        elif len(slm) < 24 and pt not in slm and _is_genuine_slm_both_closures(pt):
            slm.append(pt)

    for c in lfa:
        if len(slm) >= 24:
            break
        pt = str(c.get("problem_text") or c.get("prompt") or "").strip()
        if pt and pt not in slm and _is_genuine_slm_both_closures(pt):
            slm.append(pt)

    extra_slm = [
        *(txt for _, txt in SLM_VARIANTS),
        "Cho hình lập phương DEFG.D'E'F'G' có cạnh bằng 3. Tính thể tích khối lập phương DEFG.D'E'F'G'.",
        "Cho tứ diện đều M.NPQ cạnh bằng 2a. Gọi I là trung điểm PQ. Tính khoảng cách giữa MI và NQ.",
        (
            "Cho hình chóp P.EFGH có đáy EFGH là hình chữ nhật. "
            "Biết EF = 3a và FG = 4a. Cạnh bên PE vuông góc với mặt phẳng (EFGH). "
            "Độ dài PE = 5a. Gọi M là trung điểm PF. Gọi N là trung điểm PG. "
            "Tính thể tích khối chóp P.EFGH. Tính khoảng cách từ E đến (PGH). "
            "Tính góc giữa PF và (EFGH)."
        ),
        (
            "Cho lăng trụ đứng UVW.U'V'W' đáy UVW vuông tại U. Biết UV = 3. UW = 4. "
            "UU' = 6. Gọi I là trung điểm VW. Gọi K là trung điểm UU'. "
            "Tính thể tích lăng trụ UVW.U'V'W'. Tính khoảng cách từ U đến (VWW'V'). "
            "Tính độ dài IK."
        ),
    ]
    for pt in extra_slm:
        if len(slm) >= 24:
            break
        if pt not in slm and _is_genuine_slm_both_closures(pt):
            slm.append(pt)

    for r in unseen_pos:
        if len(slm) >= 24:
            break
        pt = str(r.get("source_text") or "").strip()
        if pt and pt not in slm and _is_genuine_slm_both_closures(pt):
            slm.append(pt)

    for c in lfca120_pos + lfca80_pos:
        if len(slm) >= 24:
            break
        pt = str(c.get("original_input") or "").strip()
        if pt and pt not in slm and _is_genuine_slm_both_closures(pt):
            slm.append(pt)

    prosp75_pos = [
        c for c in json.loads(PROSP75_PATH.read_text(encoding="utf-8"))["cases"] if not c.get("pending")
    ]
    for c in prosp75_pos:
        if len(slm) >= 24:
            break
        pt = str(c.get("full_problem_text") or "").strip()
        if pt and pt not in slm and _is_genuine_slm_both_closures(pt):
            slm.append(pt)

    if len(fast) < 32 or len(slm) < 24:
        raise RuntimeError(f"Insufficient benchmark prompts: fast={len(fast)}, slm={len(slm)}")
    return fast[:32], slm[:24]


def _tree_cpu_s() -> float:
    total = 0.0
    for pid in CWB._tree(os.getpid()):
        m = CWB._mem(pid)
        if m and m.get("cpu_s") is not None:
            total += float(m["cpu_s"])
    return total


def _benchmark_windows_arm(arm_name: str, cfg: dict[str, Any], fast_32: list[str], slm_24: list[str], *, quick: bool = False) -> dict[str, Any]:
    _apply_arm_env(cfg)
    model_key = cfg["model_key"]
    wf = cfg["wire_format"]

    # Check if model exists (e.g. AxoV10)
    try:
        spec = LSR.ensure_local_slm_provisioned(model_key=model_key, allow_download=False)
    except Exception as exc:
        return {"arm": arm_name, "status": "SKIPPED_MODEL_NOT_PROVISIONED", "error": f"{type(exc).__name__}: {exc}"}

    LSR.shutdown_global_local_slm_runtimes()
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    # 1. Cold start unwarmed (fresh runtime -> spawn -> first genuine SLM request)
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

    # 2. Warm start after warmup() (explicit server pre-warm before user request)
    rt_warm = LSR.LocalSlmRuntime()
    warmup_res = None
    if cfg["do_warmup"]:
        warmup_res = rt_warm.warmup(model_key=model_key, ctx_size=cfg["ctx_size"], allow_download=False, run_dummy_inference=True)
    else:
        # Run 1 priming pass for non-warmup arms so warm server metrics compare fairly
        run_local_slm_extraction(slm_24[0], model_key=model_key, runtime=rt_warm, allow_download=False, use_cache=False, allow_parser_reconcile=True, closure_mode=V9_CLOSURE_MODE, wire_format=wf)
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

    # 4. Genuine SLM cold cache (24 prompts, use_cache=False, cache_prompt=False) + CPU + Peak WS
    sampler = CWB.TreeSampler(os.getpid())
    sampler.start()
    cpu_before = _tree_cpu_s()
    slm_cold_e2e: list[float] = []
    slm_cold_inf: list[float] = []
    ptoks: list[int] = []
    ctoks: list[int] = []
    toks_per_s: list[float] = []
    accepted = 0
    ctx_seen: list[int] = []
    t_all = time.perf_counter()

    n_slm = 12 if quick else 24
    for idx, p in enumerate(slm_24[:n_slm]):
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
        slm_cold_e2e.append(dt_ms)
        st = ext.stage_timings_ms or {}
        slm_cold_inf.append(float(st.get("slm_inference_ms") or dt_ms))
        if st.get("prompt_tokens"):
            ptoks.append(int(st["prompt_tokens"]))
        if st.get("completion_tokens"):
            ctoks.append(int(st["completion_tokens"]))
        if st.get("tokens_per_sec"):
            toks_per_s.append(float(st["tokens_per_sec"]))
        if ext.ok:
            accepted += 1
        snap_tel = rt_warm.status()
        ctx_seen.append(int(snap_tel.get("active_ctx_size") or 0))

    wall_slm_s = time.perf_counter() - t_all
    cpu_after = _tree_cpu_s()
    sampler.stop.set()
    sampler.join(timeout=2)
    cpu_per_req_ms = round(max(0.0, (cpu_after - cpu_before) * 1000.0) / max(1, n_slm), 2)
    llama_restart_count = int(rt_warm.status().get("crash_recovery_count", 0) or 0)

    # 5. Prompt-cache warm SLM (cache_prompt=True, use_cache=False)
    prompt_cache_inf: list[float] = []
    for p in slm_24[: min(16, n_slm)]:
        # Run twice consecutively to observe llama-server KV prompt cache warm speedup on second pass
        run_local_slm_extraction(p, model_key=model_key, runtime=rt_warm, allow_download=False, use_cache=False, cache_prompt=True, allow_parser_reconcile=True, closure_mode=V9_CLOSURE_MODE, wire_format=wf)
        t_pc = time.perf_counter()
        ext_pc = run_local_slm_extraction(p, model_key=model_key, runtime=rt_warm, allow_download=False, use_cache=False, cache_prompt=True, allow_parser_reconcile=True, closure_mode=V9_CLOSURE_MODE, wire_format=wf)
        prompt_cache_inf.append(float((ext_pc.stage_timings_ms or {}).get("slm_inference_ms") or ((time.perf_counter() - t_pc) * 1000.0)))

    # 6. Extraction cache hit (16 repeated requests through LocalSlmExtractionCache on shared runtime)
    LSR.shutdown_global_local_slm_runtimes()
    shared_rt = LSR.get_shared_local_slm_runtime()
    if cfg["do_warmup"]:
        shared_rt.warmup(model_key=model_key, ctx_size=cfg["ctx_size"], allow_download=False, run_dummy_inference=True)
    get_shared_local_slm_extraction_cache().clear()
    run_local_slm_extraction(slm_24[0], model_key=model_key, allow_download=False, use_cache=True, allow_parser_reconcile=True, closure_mode=V9_CLOSURE_MODE, wire_format=wf)
    ext_hit_lats: list[float] = []
    ext_cache_hits = 0
    for _ in range(16):
        t_eh = time.perf_counter()
        ex_h = run_local_slm_extraction(slm_24[0], model_key=model_key, allow_download=False, use_cache=True, allow_parser_reconcile=True, closure_mode=V9_CLOSURE_MODE, wire_format=wf)
        ext_hit_lats.append((time.perf_counter() - t_eh) * 1000.0)
        if getattr(ex_h, "cache_hit", False):
            ext_cache_hits += 1
    shared_rt.shutdown()
    LSR.shutdown_global_local_slm_runtimes()

    # 7. Simulation cache hit (16 repeated POST /api/analyze requests in an isolated child process + SQLite DB)
    sim_hit_lats: list[float] = []
    sim_cache_hits = 0
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdb:
        db_url = f"sqlite:///{(Path(tmpdb) / 'bench_sim.db').as_posix()}"
        sim_env = dict(os.environ)
        sim_env["DATABASE_URL"] = db_url
        sim_env["HYBRID_ROUTE_MODE"] = "local-only-scoped"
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
from app.persistence.classroom_models import User, UserAccountMeta
from app.persistence.db import SessionLocal

prompt = sys.argv[1]
with TestClient(app) as client:
    with SessionLocal() as db:
        u = accounts_service.create_user(db, email="bench_sim_admin@test.local", display_name="Bench Admin", password=secrets.token_urlsafe(18), role=policy.Role.TEACHER)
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

    # 8. Mixed realistic traffic (16 fast + 16 genuine SLM uncached) at c=1 and c=4
    mixed_prompts = [fast_32[i % len(fast_32)] if i % 2 == 0 else slm_24[(i // 2) % len(slm_24)] for i in range(16 if quick else 32)]
    mixed_res: dict[str, Any] = {}
    for mc in (1, 4):
        lats_m: list[float] = []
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
            with m_lock:
                lats_m.append((time.perf_counter() - t_req) * 1000.0)

        with ThreadPoolExecutor(max_workers=mc) as ex_pool:
            list(ex_pool.map(_do_mixed, mixed_prompts))
        wall_m = time.perf_counter() - t_m0
        mixed_res[f"c{mc}"] = {
            **_stats_ms(lats_m),
            "wall_s": round(wall_m, 3),
            "throughput_req_min": round(len(mixed_prompts) / max(1e-6, wall_m) * 60.0, 2),
        }

    # 9. Genuine SLM-only concurrency sweep (c=1, 2, 4, 8; 3 reps; 0 cache hits)
    conc_sweep: dict[str, Any] = {}
    reps = 2 if quick else 3
    per_rep_reqs = 8
    conc_levels = (1, 2, 4, 8)
    for c_lvl in conc_levels:
        rep_tp: list[float] = []
        rep_lats: list[float] = []
        rep_qwaits: list[float] = []
        served_total = 0
        busy_total = 0
        for rep_i in range(reps):
            batch_prompts = [slm_24[(rep_i * per_rep_reqs + j) % len(slm_24)] for j in range(per_rep_reqs)]
            # Vary prefix space slightly per request if needed while keeping semantics identical? Wait: use_cache=False already skips LocalSlmExtractionCache!
            loc_lats: list[float] = []
            loc_qwaits: list[float] = []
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
                    )
                    dt = (time.perf_counter() - t_r) * 1000.0
                    st_c = ext_c.stage_timings_ms or {}
                    inf = float(st_c.get("slm_inference_ms") or dt)
                    qw = float(st_c.get("queue_wait_ms") if st_c.get("queue_wait_ms") is not None else max(0.0, dt - inf))
                    with loc_lock:
                        loc_lats.append(dt)
                        loc_qwaits.append(qw)
                        nonlocal served_total
                        served_total += 1
                except LSR.LocalSlmRuntimeError as exc:
                    with loc_lock:
                        if exc.reason_code == "LOCAL_SLM_BUSY":
                            nonlocal busy_total
                            busy_total += 1
                        loc_lats.append((time.perf_counter() - t_r) * 1000.0)

            with ThreadPoolExecutor(max_workers=c_lvl) as pool:
                list(pool.map(_do_slm, batch_prompts))
            wall_rep = time.perf_counter() - t_rep0
            rep_tp.append(per_rep_reqs / max(1e-6, wall_rep) * 60.0)
            rep_lats.extend(loc_lats)
            rep_qwaits.extend(loc_qwaits)

        conc_sweep[f"c{c_lvl}"] = {
            "clients": c_lvl,
            "reps": reps,
            "requests_total": reps * per_rep_reqs,
            "served_count": served_total,
            "busy_rejected_503": busy_total,
            "throughput_req_min_mean": round(float(statistics.mean(rep_tp)), 2),
            "throughput_req_min_stdev": round(float(statistics.stdev(rep_tp)) if len(rep_tp) >= 2 else 0.0, 2),
            "request_latency": _stats_ms(rep_lats),
            "queue_wait": _stats_ms(rep_qwaits),
        }

    # 10. Tight-deadline overload admission test (bounded queue -> 503 LOCAL_SLM_BUSY + clean recovery)
    overload_res = {"tested": False}
    if cfg["runtime_profile"] == "p2":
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
                    deadline_monotonic=tight_dl,
                )
                with dl_lock:
                    nonlocal dl_ok
                    dl_ok += 1
            except LSR.LocalSlmRuntimeError as exc:
                with dl_lock:
                    if exc.reason_code == "LOCAL_SLM_BUSY":
                        nonlocal dl_busy
                        dl_busy += 1
                    elif exc.reason_code == "LOCAL_SLM_TIMEOUT":
                        nonlocal dl_timeout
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
                "throughput_req_min": round(n_slm / max(1e-6, wall_slm_s) * 60.0, 2),
                "e2e": _stats_ms(slm_cold_e2e),
                "inference": _stats_ms(slm_cold_inf),
                "avg_prompt_tokens": round(statistics.mean(ptoks), 1) if ptoks else 0.0,
                "avg_completion_tokens": round(statistics.mean(ctoks), 1) if ctoks else 0.0,
                "mean_tok_per_sec": round(statistics.mean(toks_per_s), 2) if toks_per_s else 0.0,
                "max_eff_ctx_active": max(ctx_seen) if ctx_seen else 0,
                "server_restarts": llama_restart_count,
            },
            "prompt_cache_warm_slm": {
                "inference": _stats_ms(prompt_cache_inf),
            },
            "extraction_cache_hit": {
                "cache_hits": ext_cache_hits,
                "total": 16,
                **_stats_ms(ext_hit_lats),
            },
            "simulation_cache_hit": {
                "cache_hits": sim_cache_hits,
                "total": 16,
                **_stats_ms(sim_hit_lats),
            },
            "mixed_realistic_traffic": mixed_res,
        },
        "genuine_slm_concurrency_sweep": conc_sweep,
        "overload_admission_test": overload_res,
        "resource_footprint": {
            "cpu_time_per_req_ms": cpu_per_req_ms,
            "peak_combined_tree_ws_mib": round(sampler.peak_sum, 2),
            "model_size_bytes": int(spec.model_path.stat().st_size),
        },
    }


def _benchmark_linux_4c4g(arms: list[str], fast_32: list[str], slm_24: list[str]) -> dict[str, Any]:
    """Runs isolated `--cpus=4 --memory=4g --network none` Linux container benchmarks."""
    # Pre-provision Linux binary BEFORE offline container execution
    linux_prov = LSR.ensure_local_slm_provisioned(allow_download=True, platform_name="ubuntu-x64")

    # Check Docker daemon
    probe = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}} {{.OSType}}"], capture_output=True, text=True)
    if probe.returncode != 0:
        # Attempt official non-privileged Docker Desktop start with 45s wait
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

    # Build image if not present
    img_tag = "algosim-phase2-bench:local"
    img_check = subprocess.run(["docker", "image", "inspect", img_tag], capture_output=True, text=True)
    build_s = 0.0
    if img_check.returncode != 0:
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
import json, os, pathlib, shutil, sys, time
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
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
    # Stage writable /tmp/slm_cache mirroring read-only /tmp/axo-slm models & archives for native Linux extraction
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
    from app.main import app
    from app.persistence.classroom_models import UserAccountMeta
    from app.persistence.db import SessionLocal, SimulationCache
    from app.ai import local_slm_runtime as LSR
    from app.ai.local_slm_extractor import get_shared_local_slm_extraction_cache
    from app.simulation.construction import worker_pool
    import secrets

    # Pre-extract verified ubuntu-x64 llama.cpp archive into /tmp/slm_cache before request timing
    LSR.ensure_local_slm_provisioned(model_key=os.environ.get("LOCAL_SLM_MODEL"), allow_download=False)

    prompts = json.loads(pathlib.Path("/tmp/io/prompts.json").read_text(encoding="utf-8"))
    with TestClient(app) as client:
        with SessionLocal() as db:
            u = accounts_service.create_user(db, email="linux_bench_admin@test.local", display_name="Linux Bench", password=secrets.token_urlsafe(18), role=policy.Role.TEACHER)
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
        slm_ok = 0
        slm_inv = 0
        dc_attached = 0
        for idx, p in enumerate(prompts["slm"][:24]):
            ts = time.perf_counter()
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": p}}, headers=hdrs)
            slm_lats.append(round((time.perf_counter() - ts) * 1000.0, 2))
            if r.status_code == 200:
                b = r.json()
                rd = b.get("route_d") or {}
                if rd.get("status") == "SERVED":
                    slm_ok += 1
                if "SLM" in str(rd.get("extraction_mode") or "").upper() or (rd.get("slm_grounding_envelope") or {}).get("slm_invoked") is True:
                    slm_inv += 1
                dc = (b.get("envelope") or {}).get("dynamic_construction") or {}
                if dc.get("answer_agreement") == "EQUIVALENT" or (dc.get("plans_count") or 0) >= 1 or dc.get("status") == "APPLIED":
                    dc_attached += 1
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
            cname = f"algosim_p2_{arm.lower().replace('-', '_')}"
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
            parsed["model1_plus_dc_24_stats"] = _stats_ms(parsed["model1_plus_dc_24"])
            parsed["cache_hit_16_stats"] = _stats_ms(parsed["cache_hit_16"])
            linux_arms[arm] = {"status": "OK", **parsed}

    return {
        "status": "OK",
        "docker_server": probe.stdout.strip(),
        "docker_build_s": build_s,
        "arms": linux_arms,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--windows-only", action="store_true")
    parser.add_argument("--linux-only", action="store_true")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--arms", default="B0,B3,P2-C,P2-T")
    args = parser.parse_args()

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    fast_32, slm_24 = _load_benchmark_prompts()
    cfgs = _arm_configs()

    report: dict[str, Any] = {
        "schema_version": "axo-model1-phase2-runtime-benchmark/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "arms_requested": arms,
        "windows_benchmarks": {},
        "linux_docker_4c4g_benchmark": {},
    }

    if not args.linux_only:
        for arm in arms:
            if arm not in cfgs:
                raise ValueError(f"Unknown arm: {arm}")
            print(f"[Windows Runtime Bench] Running arm={arm} ...", flush=True)
            report["windows_benchmarks"][arm] = _benchmark_windows_arm(arm, cfgs[arm], fast_32, slm_24, quick=args.quick)
            print(f"[Windows Runtime Bench] Completed arm={arm}", flush=True)

    if not args.windows_only:
        print("[Linux 4c/4g Bench] Checking Docker & pre-provisioning ubuntu-x64 runtime...", flush=True)
        report["linux_docker_4c4g_benchmark"] = _benchmark_linux_4c4g(arms, fast_32, slm_24)
        print(f"[Linux 4c/4g Bench] status={report['linux_docker_4c4g_benchmark'].get('status')}", flush=True)

    raw_json = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if "C:\\Users" in raw_json or "D:\\Documents" in raw_json:
        raise AssertionError("Unredacted local path leaked into runtime benchmark JSON!")
    RESULTS_PATH.write_text(raw_json, encoding="utf-8")
    print(f"[SAVED] {RESULTS_PATH.relative_to(REPO_ROOT).as_posix()}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
